"""Validate data/src/*.json against docs/CONTRACT.md and write site/data/<league>.js (FM_LEAGUE, default laliga).  py tools/build.py [--check <file.json> | --no-fotmob]
--no-fotmob leaves FotMob's values and photos out of the file itself (set SHOW_FOTMOB to false in site/js/config.js too)."""
import json, re, sys
from datetime import date
from pathlib import Path
from league import CLUBS, KEY, LEAGUES, L as LG, ROOT, SRC, fold
ORDER = ("laliga", "epl", "seriea", "bundesliga", "ligue1")
KINDS = {"official", "press", "market", "estimate", "tm"}
TYPES = {"transfer", "loan", "free", "loan-end", "release", "option", "academy", "retired"}
FIN = set("revenue matchday broadcast commercial other transfer_income wages amortisation costs net_result net_debt budget_income squad_limit".split())
DAY = re.compile(r"^\d{4}(-\d\d(-\d\d)?)?$")

def figure(f, where, S, err, text=False):
    if f is None: return
    if not isinstance(f, dict) or "v" not in f: err.append(f"{where}: not a figure"); return
    for s in f.get("src") or []:
        if s not in S: err.append(f"{where}: source {s} not defined")
    if f["v"] is None:
        if not text and not f.get("status"): err.append(f"{where}: empty without status")
        return
    if f.get("kind") not in KINDS: err.append(f"{where}: kind {f.get('kind')}")
    if not f.get("src"): err.append(f"{where}: no source")
    if not DAY.match(str(f.get("date") or "")): err.append(f"{where}: date {f.get('date')}")
    if not text:
        if not isinstance(f["v"], (int, float)): err.append(f"{where}: v is not a number")
        elif not all(isinstance(f.get(k), (int, float, type(None))) for k in ("lo", "hi")): err.append(f"{where}: lo/hi")
        elif (f.get("lo") is not None and f["lo"] > f["v"]) or (f.get("hi") is not None and f["hi"] < f["v"]): err.append(f"{where}: v outside lo..hi")
    if f.get("kind") == "estimate" and (f.get("lo") is None or f.get("hi") is None or not f.get("note")): err.append(f"{where}: estimate needs lo, hi, note")

def check(name, d):
    err, S = [], d.get("sources") or {}
    for k, s in S.items():
        if not s.get("title") or not s.get("url"): err.append(f"source {k}: title/url missing")
    F = lambda f, w, **k: figure(f, w, S, err, **k)
    if name == "rsoccer":
        if sorted(c["id"] for c in d["clubs"]) != sorted(CLUBS): err.append("clubs are not the league's ids")
        for p in d["players"]:
            if p["club"] not in CLUBS: err.append(f"{p['name']}: club {p['club']}")
            F(p.get("mv"), p["name"] + " mv")
    elif name == "transfers":
        seen = set()
        for t in d["transfers"]:
            w = f"{t.get('id')} {t.get('player')}"
            if t["id"] in seen: err.append(w + ": id twice")
            seen.add(t["id"])
            if t["type"] not in TYPES: err.append(f"{w}: type {t['type']}")
            if not any((t[k] or {}).get("id") in CLUBS for k in ("from", "to")): err.append(w + ": no club of this league")
            for k in ("from", "to"):
                if (t[k] or {}).get("id") not in CLUBS + [None]: err.append(f"{w}: {k}.id")
            F(t.get("fee"), w + " fee"); F(t.get("fee_max"), w + " fee_max")
            for s in t.get("src") or []:
                if s not in S: err.append(f"{w}: source {s}")
    elif name == "finance":
        for c, ys in d["clubs"].items():
            if c not in CLUBS: err.append(f"club {c}")
            for y, ms in ys.items():
                for m, f in ms.items():
                    if m not in FIN: err.append(f"{c} {y}: metric {m}")
                    F(f, f"{c} {y} {m}")
    elif name == "values":
        for k, f in d["values"].items(): F(f, k + " est")
    elif name == "history":
        for c, ys in d["clubs"].items():
            if c not in CLUBS: err.append(f"club {c}")
            for y, h in ys.items():
                for x in h["deals"]:
                    if x["v"] and not isinstance(x["v"], (int, float)): err.append(f"{c} {y} {x['p']}: v")
                    for k in [h["src"]] + (x["ref"] if x["v"] else []):
                        if k not in S: err.append(f"{c} {y} {x['p']}: source {k}")
    elif name == "future":
        for c, l in [*d["clubs"].items(), *d.get("buyback", {}).items()]:
            for x in l:
                if x["get"] and not (x["get"]["lo"] <= x["get"]["v"] <= x["get"]["hi"]): err.append(f"{c} {x['player']}: range")
    elif name == "limits":
        for c, ys in {**d["clubs"], "league": d["league"]}.items():
            if c not in CLUBS + ["league"]: err.append(f"club {c}")
            for y, ms in ys.items():
                for m in ("summer", "winter", "final"): F(ms.get(m), f"{c} {y} {m}")
    elif name == "clauses":
        for p in d["players"]:
            w = p["player"]; F(p.get("contract_until"), w + " contract", text=True); F(p.get("release"), w + " release")
            for b in p.get("buyback") or []: F(b.get("fee"), w + " buyback")
            for b in p.get("sellon") or []: F(b.get("pct"), w + " sellon")
    return err

def clubs():
    """club name in any spelling -> (league, id, name)"""
    from parse_transfers import ckey; M = {}
    for k, l in LEAGUES.items():
        for c in l["clubs"]:
            for n in [c["rs"], c["wiki"], c["en"], *c.get("aliases", [])]: M[fold(n)] = M[ckey(n)] = (k, c["id"], c["en"])
    return lambda n: M.get(fold(n or "")) or M.get(ckey(n or ""))
def share(out):
    """a share or buy-back between clubs of two leagues is written in one league's file: the other league gets it too"""
    where = clubs(); mine = lambda n: n in CLUBS
    for p in out["players"]:                                                              # "Inter" as plain text -> no id here, but the same name everywhere
        for b in (p.get("sellon") or []) + (p.get("buyback") or []):
            w = where(b.get("holder"));
            if not b.get("holder_id") and w and w[0] == KEY: b["holder_id"] = w[1]
    for k in LEAGUES:
        if k == KEY or not ((ROOT / f"data/src/{k}/clauses.json").exists() or (ROOT / f"data/src/{k}/clauses_a.json").exists()): continue
        d = load("clauses", ROOT / f"data/src/{k}"); ids = {c["id"]: c["en"] for c in LEAGUES[k]["clubs"]}
        for p in d["players"]:
            at = (k, p["club"], ids[p["club"]]) if p["club"] in ids else where(p["club"]); take = {}
            for f in ("sellon", "buyback"):
                for b in p.get(f) or []:
                    h = (k, b["holder_id"], ids.get(b["holder_id"])) if b.get("holder_id") in ids else where(b.get("holder"))
                    if (h and h[0] == KEY) or (at and at[0] == KEY): take.setdefault(f, []).append({**b, "holder": h[2] if h else b.get("holder"), "holder_id": h[1] if h and h[0] == KEY else None})
            if not take: continue
            club = at[1] if at and at[0] == KEY else at[2] if at else p["club"]
            q = next((x for x in out["players"] if fold(x["player"]) == fold(p["player"]) and (x["club"] == club or (at and (where(x["club"]) or [0, 0])[1] == at[1]))), None)
            if not q: q = {"pid": None, "player": p["player"], "club": club, "contract_until": None, "release": None, "release_notes": None, "buyback": [], "sellon": []}; out["players"].append(q)
            for f, l in take.items():
                for b in l:
                    if any((x.get("holder_id") or fold(x.get("holder") or "")) == (b["holder_id"] or fold(b["holder"] or "")) for x in q.get(f) or []): continue
                    b = json.loads(json.dumps(b))
                    for g in [x for x in (b.get("pct"), b.get("fee"), b) if isinstance(x, dict) and x.get("src")]:
                        for i in g["src"]: out["sources"][i + "-" + k] = d["sources"][i]
                        g["src"] = [i + "-" + k for i in g["src"]]
                    q[f] = (q.get(f) or []) + [b]
    return out
def load(n, SRC=SRC):
    """data/src/<league>/<n>.json, or its parts <n>_a.json, <n>_b.json... joined; the same source id for two different pages gets a new name"""
    f = SRC / (n + ".json")
    if f.exists(): d = json.loads(f.read_text(encoding="utf-8")); return share(d) if n == "clauses" and f.parent.name == KEY else d
    out = None
    for g in sorted(SRC.glob(n + "_?.json")):
        t = g.read_text(encoding="utf-8"); d = json.loads(t)
        if out is None: out = d; continue
        for k, x in list(d["sources"].items()):
            if k in out["sources"] and out["sources"][k]["url"] != x["url"]: t = t.replace(json.dumps(k), json.dumps(k + g.stem[-1]))
        d = json.loads(t); out["sources"].update(d["sources"])
        for k, v in d.items():
            if k == "sources": continue
            if isinstance(v, list): out[k] = out.get(k, []) + v
            elif isinstance(v, dict): out.setdefault(k, {}).update(v)
    if n == "clauses" and out:                                                            # one man in two parts: one record
        seen, keep = {}, []
        for p in out["players"]:
            q = seen.get((fold(p["player"]), p["club"]))
            if not q: seen[fold(p["player"]), p["club"]] = p; keep.append(p); continue
            for a, v in p.items():
                if isinstance(v, list) and isinstance(q.get(a), list): q[a] += [x for x in v if not any((x.get("holder_id") or x.get("holder")) == (z.get("holder_id") or z.get("holder")) for z in q[a])]
                elif not q.get(a) or (isinstance(q[a], dict) and q[a].get("v") is None and isinstance(v, dict) and v.get("v") is not None): q[a] = v
        out["players"] = keep
        if SRC.name == KEY: share(out)
    return out

def tests():
    """the value model's test results shown on the method page: [text key, sales, median error, range holds]"""
    f = ROOT / "docs" / "research" / ("values.json" if KEY == "laliga" else f"values_{KEY}.json")
    if not f.exists(): return []
    T = json.loads(f.read_text(encoding="utf-8"))["test"]; p = lambda x: f"{round(x * 100)}%"
    return [[k, x["ours"]["n"], p(x["ours"]["median_error"]), p(x["range_holds"])] for k, x in zip(("me_val_all", "me_val_ll"), T.values())]

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    only = Path(sys.argv[2]).stem if len(sys.argv) > 2 and sys.argv[1] == "--check" else None
    D, bad = {}, 0
    for n in ("rsoccer", "transfers", "finance", "clauses", "values", "limits", "history", "future"):
        if only and n != only or (x := load(n)) is None: continue
        D[n] = x; e = check(n, D[n]); bad += len(e)
        print(f"{n}: {'OK' if not e else str(len(e)) + ' problem(s)'}")
        for x in e[:60]: print("  -", x)
    if only or bad: sys.exit(1 if bad else 0)
    R, T, C = D.get("rsoccer", {}), D.get("transfers", {}), D.get("clauses", {})
    by = {}
    for p in R.get("players", []): by.setdefault(fold(p["name"]), []).append(p)
    ids = {p["pid"] for p in R.get("players", [])}
    miss = []
    for p in R.get("players", []): p["est"] = {k: v for k, v in f.items() if k != "used"} if (f := D.get("values", {}).get("values", {}).get(p["pid"])) else None
    def link(name, pid, clubs):
        if pid and str(pid) in ids: return str(pid)
        hit = [p for p in by.get(fold(name), []) if p["club"] in clubs] or (by.get(fold(name), []) if not clubs else [])
        if len(hit) == 1: return hit[0]["pid"]
        return str(pid) if pid else None
    for t in T.get("transfers", []): t["pid"] = link(t["player"], t.get("pid"), {t["from"].get("id"), t["to"].get("id")} - {None})
    pl = {p["pid"]: p for p in R.get("players", [])}                                    # sold for good this season but still in the season's squad list: not the club's any more
    for t in T.get("transfers", []):
        p = pl.get(t["pid"])
        if p and t["window"].endswith("2026-summer") and t["type"] in ("transfer", "free", "release", "option") and t["from"].get("id") == p["club"] != t["to"].get("id"): p["left"] = t["to"].get("name") or "?"
    print("left the club this season:", ", ".join(p["name"] for p in pl.values() if p.get("left")))
    for p in C.get("players", []):
        p["pid"] = link(p["player"], p.get("pid"), {p["club"]})
        if p["club"] in CLUBS and p["pid"] not in ids: miss.append(f"{p['player']} ({p['club']})")
    pf, cf = SRC / "photos.json", ROOT / "sources/commons.json"; ph = json.loads(pf.read_text(encoding="utf-8")) if pf.exists() else {}; W = json.loads(cf.read_text(encoding="utf-8")) if cf.exists() else {}; pics, at = [], {}
    def face(o, k):
        i = ph.get(k); o.pop("ph", None)
        if isinstance(i, str):                                                          # a Commons picture: address, author and licence go along
            if i not in at: w = W[i[2:]]; at[i] = len(pics); pics.append([w["thumb"], i[2:], w["author"], w["licence"], w["page"]])
            i = "c%d" % at[i]
        if i: o["ph"] = i
    for t in T.get("transfers", []): face(t, "t:" + t["id"])
    for p in C.get("players", []): face(p, f"c:{p['player']}|{p['club']}")
    for p in R.get("players", []): face(p, "p:" + p["pid"])
    for c, ys in D.get("history", {}).get("clubs", {}).items():
        for y, h in ys.items():
            for d in h["deals"]: face(d, f"h:{c}|{y}|{'in' if d['in'] else 'out'}|{d['p']}")
    src = {}
    for n in D: src.update(D[n].get("sources") or {})
    for k, x in src.items():                                                              # a club site with foreign code in its pages (seen 2026-12-23): named, not linked
        if "lemansfc.fr" in x["url"]: src[k] = {**x, "url": "", "title": x["title"] + " (no link: the site looks hacked)"}
    out = {"meta": {"league": KEY, "season": "2026-27", "name": LG["name"], "test": tests(), "built": date.today().isoformat(), "rsoccer": R.get("generated")},
           "clubs": R.get("clubs", []), "players": R.get("players", []), "transfers": T.get("transfers", []),
           "finance": {k: v for k, v in D.get("finance", {}).items() if k != "sources"}, "limits": {k: v for k, v in D.get("limits", {}).items() if k != "sources"}, "clauses": C.get("players", []), "history": {"clubs": D.get("history", {}).get("clubs", {})}, "future": D.get("future", {}), "pics": pics, "sources": src}
    for ys in out["history"]["clubs"].values():                                           # the pages draw no loan without a fee, and no source for a missing or zero fee
        for h in ys.values():
            h["deals"] = [d for d in h["deals"] if d["ty"] != "loan" or d["v"] is not None]
            for d in h["deals"]:
                if not d["v"]: d.pop("ref", None); d.pop("note", None)
    names = set(re.findall(r'"([a-z]+-[^"]+)"', json.dumps([out[k] for k in ("transfers", "finance", "clauses", "players", "limits", "history", "future")], ensure_ascii=False)))
    for k in [k for k in src if k not in names and not k.startswith("v-")]: del src[k]
    if "--no-fotmob" in sys.argv:
        for p in out["players"]:
            p["mv"] = None
            for k in [k for k, v in p.items() if isinstance(v, str) and "fotmob" in v.lower()]: p[k] = None
        used = set(re.findall(r'"([^"]+)"', json.dumps([out[k] for k in ("transfers", "finance", "clauses", "players", "limits", "history", "future")], ensure_ascii=False)))
        for k in [k for k, v in src.items() if "fotmob" in v["url"].lower()]:
            if k not in used: del src[k]
    f = ROOT / "site" / "data" / (KEY + ".js"); f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("// GENERATED by tools/build.py\nwindow.FM=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    live = [k for k in ORDER if k in LEAGUES and (f.parent / (k + ".js")).exists()] + [k for k in LEAGUES if k not in ORDER and (f.parent / (k + ".js")).exists()]
    (f.parent / "leagues.js").write_text("// GENERATED by tools/build.py\nwindow.FM_LEAGUES=" + json.dumps([{"key": k, "name": LEAGUES[k]["name"]} for k in live], ensure_ascii=False) + ";\n", encoding="utf-8")
    print("wrote", f.name, round(f.stat().st_size / 1024), "KB;", len(src), "sources")
    if miss: print("clause players not in RSoccer's squads:", "; ".join(miss))
if __name__ == "__main__": main()
