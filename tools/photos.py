"""A photo for everyone the site names: FotMob ids already held by RSoccer and the raw match files (nothing is asked of FotMob).   py tools/photos.py [--missing]
A name is not enough: the id must have played for one of the clubs of the deal (or be the squad player's own id). Without that the name is accepted only when
one id alone carries it, it has two words or more, and the birth year does not contradict it. Writes data/src/<league>/photos.json: {"t:<deal id>" | "c:<player>|<club>" | "h:<club>|<season>|<in/out>|<player>": id}."""
import collections, difflib, json, re, sys
from league import CLUBS, HAND, KEY, L as LG, LEAGUES, ROOT, SRC, fold
from from_rsoccer import RS, js_value
import parse_transfers as P

def key(n):
    """club name without FC, CF..."""
    return P.ckey(n or "")

def pool():
    """id -> {names, clubs}: every season file of RSoccer + the id lists kept in the raw match files"""
    D = collections.defaultdict(lambda: {"n": set(), "c": set()})
    K = {n: i for i, n in enumerate(js_value("cross_index.js", "window.RS_XI=")["fields"])}
    for f in sorted(RS.glob("cross/*.js")):
        if f.stem.endswith("_m"): continue
        X = js_value(f"cross/{f.stem}.js", f'RS_X["{f.stem}"]=')
        for p in X["players"]:
            ph = p[K["ph"]]
            if isinstance(ph, int) and ph > 0: D[ph]["n"].add(fold(p[K["n"]])); D[ph]["c"].add(key(p[K["t"]]))
    f = ROOT / "private/fotmob_ids.json"
    if f.exists():
        for i, r in json.loads(f.read_text(encoding="utf-8")).items(): D[int(i)]["n"] |= {fold(n) for n in r["names"]}; D[int(i)]["c"] |= {key(c) for c in r.get("clubs", [])}
    f = ROOT / "sources/photo_ids.json"                                        # found one by one, each checked: {name, clubs, id}
    if f.exists():
        for r in json.loads(f.read_text(encoding="utf-8")): D[int(r["id"])]["n"].add(fold(r["name"])); D[int(r["id"])]["c"] |= {key(c) for c in r["clubs"]}
    return D

def careers():
    """name -> [the clubs of each man of that name], from the private dataset's transfers: used only to tell people apart"""
    import csv, gzip
    B = collections.defaultdict(lambda: collections.defaultdict(set)); f = ROOT / "private/tm/transfers.csv.gz"
    if f.exists():
        with gzip.open(f, "rt", encoding="utf-8") as h:
            for r in csv.DictReader(h): B[fold(r["player_name"])][r["player_id"]] |= {key(r["from_club_name"]), key(r["to_club_name"])}
    return B

def touch(A, B): return any(a and b and (a == b or set(a.split()) <= set(b.split()) or set(b.split()) <= set(a.split())) for a in A for b in B)

def chains():
    """name -> groups of clubs joined by his own deals on this site, all leagues: Bodø > Rennes, Rennes > Southampton, Southampton > Hamburg is one man"""
    G = collections.defaultdict(list)
    def put(n, *c):
        c = {key(x) for x in c if x} - {""}
        if len(c) < 2: return
        L = G[P.TK(n)]; hit = [g for g in L if g & c]; new = set().union(c, *hit); G[P.TK(n)] = [g for g in L if g not in hit] + [new]
    for k, l in LEAGUES.items():
        nm = {c["id"]: c["rs"] for c in l["clubs"]}; f, g = (ROOT / f"data/src/{k}/{x}.json" for x in ("transfers", "history"))
        if f.exists():
            for t in json.loads(f.read_text(encoding="utf-8"))["transfers"]: put(t["player"], t["from"]["name"], t["to"]["name"])
        if g.exists():
            for c, ys in json.loads(g.read_text(encoding="utf-8"))["clubs"].items():
                for h in ys.values():
                    for d in h["deals"]: put(d["p"], nm.get(c), d["o"])
    return G

class Find:
    def __init__(self):
        self.G = chains(); self.D = pool(); self.K = careers(); self.by, self.word = collections.defaultdict(set), collections.defaultdict(set)
        for i, r in self.D.items():
            for n in r["n"]:
                self.by[n].add(i)
                for w in n.split():
                    if len(w) > 3: self.word[w].add(i)
    def __call__(self, name, clubs):
        n = P.TK(name); C = {key(c) for c in clubs if c}
        for g in self.G.get(n, ()):
            if g & C: C = C | g
        same = lambda i: touch(self.D[i]["c"], C)
        e = self.by.get(n, set()); h = [i for i in e if same(i)]
        if len(h) == 1: return h[0], "name+club"
        if not h:                                                               # Dani / Daniel, two surnames...: the club is required
            near = {i for w in n.split() if len(w) > 3 for i in self.word[w] if same(i) and any(P.same_player(name, m) for m in self.D[i]["n"])}
            if len(near) == 1: return next(iter(near)), "near+club"
            if not near:                                                        # Đorđe / Djordje: same club, same surname, nearly the same first name
                near = {i for i in self.word.get(n.split()[-1] if n else "", ()) if same(i) and any(m.split()[-1] == n.split()[-1] and difflib.SequenceMatcher(None, m, n).ratio() > .78 for m in self.D[i]["n"])}
                if len(near) == 1: return next(iter(near)), "near+club"
            m = [c for c in self.K.get(n, {}).values() if touch(c, C)]
            g = [i for i in e if any(touch(c, self.D[i]["c"]) for c in m)]
            if len(g) == 1: return g[0], "name+career"
            if len(e) == 1 and len(self.K.get(n, {})) == 1 and m and len(n.split()) > 1: return next(iter(e)), "only one of that name, and the deal is in the career"
            if len(e) == 1 and len(n.split()) > 1: return None, "same name, not proven"
        return None, "two people" if len(h) > 1 or len(e) > 1 else "not found"

def main():
    sys.stdout.reconfigure(encoding="utf-8"); J = lambda n: json.loads((SRC / (n + ".json")).read_text(encoding="utf-8")) if (SRC / (n + ".json")).exists() else None
    import build; F = Find(); R = {p["pid"]: p for p in J("rsoccer")["players"]}; nm = {c["id"]: c["rs"] for l in LEAGUES.values() for c in l["clubs"]}; out, how, miss, person = {}, collections.Counter(), collections.defaultdict(set), {}
    squad = {(fold(p["name"]), p["club"]): p for p in R.values()}
    A, W = (json.loads(f.read_text(encoding="utf-8")) if (f := g).exists() else {} for g in (HAND / "articles.json", ROOT / "sources/commons.json"))
    def put(k, name, clubs, pid=None, where="", see=True):
        q = R.get(pid) if pid else None
        if q and q["photo"]: how["squad"] += 1; return
        i, h = F(name, clubs)
        if not i and W.get(A.get(P.TK(name))): i, h = "c:" + A[P.TK(name)], "commons"
        how[h] += 1
        if i: out[k] = i; person.setdefault((fold(name), i), set()).add(h)
        else: miss[fold(name)].add(("* " if see else "") + f"{name} | {' / '.join(sorted({c for c in clubs if c}))} | {where} | {h}")
    for t in J("transfers")["transfers"]: put("t:" + t["id"], t["player"], [t["from"]["name"], t["to"]["name"], nm.get(t["from"]["id"]), nm.get(t["to"]["id"])], t.get("pid"), t["window"])
    for c in (build.load("clauses") or {"players": []})["players"]:
        s = squad.get((fold(c["player"]), c["club"])); put(f"c:{c['player']}|{c['club']}", c["player"], [nm.get(c["club"], c["club"])] + [b.get("holder") for k in ("sellon", "buyback") for b in c.get(k) or []], (s or {}).get("pid") or c.get("pid"), "clause")
    for c, ys in (J("history") or {"clubs": {}})["clubs"].items():
        for y, h in ys.items():
            for d in h["deals"]: put(f"h:{c}|{y}|{'in' if d['in'] else 'out'}|{d['p']}", d["p"], [nm[c], d["o"], nm.get(d["oid"])], None, f"{c} {y} {d['ty']}", bool(d["v"]))
    for p in R.values():
        if not p["photo"]: put("p:" + p["pid"], p["name"], [nm[p["club"]]], None, "squad " + p["club"])
    (SRC / "photos.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(dict(how)); seen = [v for v in miss.values() if any(x[:2] == "* " for x in v)]; print("names without a photo:", len(miss), "; shown with a face or initials on the site:", len(seen)); alone = sorted({n for (n, i), h in person.items() if h == {"name alone"}}); print("by the name alone:", len(alone))
    w = ROOT / f"private/work/{KEY}_nophoto.txt"; w.parent.mkdir(parents=True, exist_ok=True); w.write_text("\n".join(x.removeprefix("* ") for v in miss.values() for x in sorted(v)), encoding="utf-8")
    if "--missing" in sys.argv: print("\n".join(sorted(sorted(v)[0] for v in seen)))
if __name__ == "__main__": main()
