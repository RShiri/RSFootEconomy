"""Validate data/src/*.json against docs/CONTRACT.md and write site/data/laliga.js.  py tools/build.py [--check <file.json> | --no-fotmob]
--no-fotmob leaves FotMob's values and photos out of the file itself (set SHOW_FOTMOB to false in site/js/config.js too)."""
import json, re, sys, unicodedata
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "src"
CLUBS = "alaves athletic atletico barcelona betis celta deportivo elche espanyol getafe levante malaga osasuna racing rayo real-madrid real-sociedad sevilla valencia villarreal".split()
KINDS = {"official", "press", "market", "estimate"}
TYPES = {"transfer", "loan", "free", "loan-end", "release", "option", "academy", "retired"}
FIN = set("revenue matchday broadcast commercial other transfer_income wages amortisation costs net_result net_debt budget_income squad_limit".split())
DAY = re.compile(r"^\d{4}(-\d\d(-\d\d)?)?$")

def fold(s):
    s = s.replace("ø", "o").replace("Ø", "O").replace("ł", "l").replace("ı", "i").replace("đ", "d").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip()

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
        if sorted(c["id"] for c in d["clubs"]) != sorted(CLUBS): err.append("clubs are not the 20 ids")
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
            if not any((t[k] or {}).get("id") in CLUBS for k in ("from", "to")): err.append(w + ": no La Liga club")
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
        for c, l in d["clubs"].items():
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

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    only = Path(sys.argv[2]).stem if len(sys.argv) > 2 and sys.argv[1] == "--check" else None
    D, bad = {}, 0
    for n in ("rsoccer", "transfers", "finance", "clauses", "values", "limits", "history", "future"):
        f = SRC / (n + ".json")
        if (only and n != only) or not f.exists(): continue
        D[n] = json.loads(f.read_text(encoding="utf-8")); e = check(n, D[n]); bad += len(e)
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
    src = {}
    for n in D: src.update(D[n].get("sources") or {})
    out = {"meta": {"league": "laliga", "season": "2026-27", "built": date.today().isoformat(), "rsoccer": R.get("generated")},
           "clubs": R.get("clubs", []), "players": R.get("players", []), "transfers": T.get("transfers", []),
           "finance": {k: v for k, v in D.get("finance", {}).items() if k != "sources"}, "limits": {k: v for k, v in D.get("limits", {}).items() if k != "sources"}, "clauses": C.get("players", []), "history": {"clubs": D.get("history", {}).get("clubs", {})}, "future": D.get("future", {}), "sources": src}
    if "--no-fotmob" in sys.argv:
        for p in out["players"]:
            p["mv"] = None
            for k in [k for k, v in p.items() if isinstance(v, str) and "fotmob" in v.lower()]: p[k] = None
        used = set(re.findall(r'"([^"]+)"', json.dumps([out[k] for k in ("transfers", "finance", "clauses", "players", "limits", "history", "future")], ensure_ascii=False)))
        for k in [k for k, v in src.items() if "fotmob" in v["url"].lower()]:
            if k not in used: del src[k]
    f = ROOT / "site" / "data" / "laliga.js"; f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("// GENERATED by tools/build.py\nwindow.FM=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print("wrote", f.name, round(f.stat().st_size / 1024), "KB;", len(src), "sources")
    if miss: print("clause players not in RSoccer's squads:", "; ".join(miss))
if __name__ == "__main__": main()
