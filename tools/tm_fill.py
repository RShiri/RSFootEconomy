"""Fees no other source gave, from Transfermarkt's league pages (saved by hand in private/tm_pages, never fetched).   py tools/tm_fill.py
The owner's decision, 2026-12-23: shown, marked as Transfermarkt's own figure (kind "tm"). Only an unknown fee is filled; a figure with a source of its own is never touched, no deal is added,
and a loan takes only a loan fee, a purchase only a price. Runs after across.py, for all leagues together, so both clubs of a deal get the same figure."""
import collections, json, os, re, subprocess, sys
from datetime import date
import parse_transfers as P
from league import LEAGUES, ROOT
CODE = {"laliga": ("laliga", "ES1"), "epl": ("premier-league", "GB1"), "seriea": ("serie-a", "IT1"), "bundesliga": ("bundesliga", "L1"), "ligue1": ("ligue-1", "FR1")}
NOTE = {"en": "Transfermarkt's figure, often its own estimate. We found no club statement or press report for it.", "he": "הסכום של Transfermarkt, שהוא לא פעם הערכה שלו. לא מצאנו לו הודעת מועדון או דיווח בתקשורת."}
def rows():
    import tm_page as M; from league import KEY
    print(json.dumps({f.stem[-4:]: M.read(int(f.stem[-4:])) for f in (ROOT / "private/tm_pages").glob(KEY + "_*.htm") if int(f.stem[-4:]) <= 2026}))
def once(H):
    """One move listed twice on a club's page (the player's real club, and once more with no club or a B team) is one deal; the row with a real club wins, across.py has matched it with the other side."""
    for c, ys in H["clubs"].items():
        for y, r in ys.items():
            for i, d in enumerate(r["deals"]):
                for x in r["deals"][i + 1:]:
                    if d.get("gone") or x.get("gone") or x["in"] != d["in"] or "loan" in (x["ty"], d["ty"]) or P.fold(x["p"]) != P.fold(d["p"]): continue
                    rank = lambda q: (q["v"] is not None, bool(q["o"]) and q["o"] != "Retired" and not re.search(r"\b(U\d\d|B|II|Futuro|youth)\b", q["o"]), bool(q["oid"] or q.get("xid")), bool(q.get("own")))
                    w, l = (d, x) if rank(d) >= rank(x) else (x, d)
                    if rank(l)[1] and not rank(w)[1]: w.update({k: l[k] for k in ("o", "oid", "lg", "xid") if k in l})
                    l["gone"] = 1; print("listed twice:", c, y, w["p"], w["o"], w["v"], "| dropped", l["o"], l["v"])
            r["deals"] = [d for d in r["deals"] if not d.get("gone")]
def main():
    if len(sys.argv) > 1: return rows()
    sys.stdout.reconfigure(encoding="utf-8"); R = collections.defaultdict(list); SRC = {}; have = [k for k in LEAGUES if (ROOT / f"data/src/{k}/transfers.json").exists()]
    if not list((ROOT / "private/tm_pages").glob("*.htm")): raise SystemExit("private/tm_pages is empty: Transfermarkt's figures would disappear from the site")
    ps = {k: subprocess.Popen([sys.executable, __file__, "rows"], env={**os.environ, "FM_LEAGUE": k, "PYTHONIOENCODING": "utf-8"}, stdout=subprocess.PIPE) for k in have}
    for k, p in ps.items():
        for y, l in json.loads(p.communicate()[0].decode("utf-8")).items():
            y = int(y); s = f"{y}-{str(y + 1)[2:]}"; i = f"w-tm-{k}-{y}"; d = date.fromtimestamp((ROOT / f"private/tm_pages/{k}_{y}.htm").stat().st_mtime).isoformat()
            SRC[i] = {"title": f"{LEAGUES[k]['name']['en']}, transfers {y}/{str(y + 1)[2:]}", "publisher": "Transfermarkt", "url": f"https://www.transfermarkt.com/{CODE[k][0]}/transfers/wettbewerb/{CODE[k][1]}/plus/?saison_id={y}", "date": d, "kind": "tm"}
            for r in l: R[s, r["club"], r["in"]].append((r, i))
    def look(s, sides, name, loan):
        """sides: [(club id, came in?)]"""
        for c, inn in sides:
            q = [(r["f"]["v"], i) for r, i in R.get((s, c, inn), ()) if r["f"]["v"] is not None and not re.search("end of loan", r["f"]["txt"], re.I) and P.same_player(r["p"], name) and (r["f"]["loan"] == loan)]
            if len({v for v, _ in q}) == 1 and not (loan and not q[0][0]): return q[0]
        return None
    for k in have:
        n = collections.Counter(); T, H = (json.loads((ROOT / f"data/src/{k}/{x}.json").read_text(encoding="utf-8")) for x in ("transfers", "history"))
        once(H)
        for t in T["transfers"]:
            if t["type"] not in ("transfer", "option", "loan") or (t.get("fee") or {}).get("v") is not None: continue
            y = int(t["window"][:4]) - ("winter" in t["window"]); g = look(f"{y}-{str(y + 1)[2:]}", [(t[a]["id"] or t[a].get("xid"), a == "to") for a in ("to", "from")], t["player"], t["type"] == "loan")
            if g: t["fee"] = {"v": g[0], "lo": None, "hi": None, "kind": "tm", "date": SRC[g[1]]["date"], "src": [g[1]], "note": NOTE}; t["fee_max"] = None; T["sources"][g[1]] = SRC[g[1]]; n["now, loan" if t["type"] == "loan" else "now, no fee" if not g[0] else "now"] += 1
        for c, ys in H["clubs"].items():
            for s, h in ys.items():
                for d in h["deals"]:
                    if d["v"] is not None: continue
                    o = d["oid"] or d.get("xid")
                    q = next((x for x in H["clubs"].get(d["oid"], {}).get(s, {"deals": []})["deals"] if x["in"] != d["in"] and x["v"] is not None and not x.get("tm") and (x["ty"] == "loan") == (d["ty"] == "loan") and P.same_player(x["p"], d["p"])), None) if d["oid"] else None
                    if q: d.update({f: q[f] for f in ("v", "lo", "hi", "note", "ref", "own") if f in q}); n["past, from the other club's page"] += 1; continue
                    g = look(s, [(c, d["in"]), (o, not d["in"])], d["p"], d["ty"] == "loan")
                    if g: d.update(v=g[0], note=NOTE, ref=[g[1]], own=1, tm=1); H["sources"][g[1]] = SRC[g[1]]; n["past, loan" if d["ty"] == "loan" else "past, no fee" if not g[0] else "past"] += 1
        for x, D in (("transfers", T), ("history", H)): (ROOT / f"data/src/{k}/{x}.json").write_text(json.dumps(D, ensure_ascii=False, **({"indent": 1} if x == "transfers" else {"separators": (",", ":")})), encoding="utf-8")
        print(k, dict(n))
if __name__ == "__main__": main()
