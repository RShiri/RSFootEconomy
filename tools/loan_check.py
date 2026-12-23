"""Loans whose sum is really the price of the option (or of the purchase that followed), all leagues.   py tools/loan_check.py  -> sources/not_loan_fees.json
The article tables often print "Loan, €15m option": that is not money paid. A loan's sum read from a table stays only when the pages saved by hand (private/, a check only) have a loan fee
of about that size; when they have a purchase of about that size the deal was a purchase. No figure is written. history.py and parse_transfers.py read the list."""
import collections, json, subprocess, sys, os
from league import LEAGUES, ROOT, fold
def one():
    import parse_transfers as P, tm_page as M; from league import KEY, SRC
    R = collections.defaultdict(list); HD = collections.defaultdict(set)
    for f in (ROOT / "sources").glob("*/transfer_fees*.json"):
        for x in json.loads(f.read_text(encoding="utf-8")): HD[x["window"]].add(x["player"])
    for f in (ROOT / "private/tm_pages").glob(f"{KEY}_*.htm"):
        y = int(f.stem[-4:])
        if y > 2026: continue
        for r in M.read(y): R[r["club"], f"{y}-{str(y + 1)[2:]}", r["in"]].append(r)
    H = json.loads((SRC / "history.json").read_text(encoding="utf-8"))["clubs"]; T = json.loads((SRC / "transfers.json").read_text(encoding="utf-8"))["transfers"]; D = []
    for c, ys in H.items():
        for s, r in ys.items(): D += [(c, s, d["in"], d["p"], d["v"], d.get("own") or d.get("note")) for d in r["deals"] if d["ty"] == "loan" and d["v"] and not d.get("tm")]
    for t in T:
        if t["type"] == "loan" and (t.get("fee") or {}).get("v") and t["fee"].get("kind") != "tm":
            y = int(t["window"][:4]) - ("winter" in t["window"]); s = f"{y}-{str(y + 1)[2:]}"
            D += [(t[k]["id"], s, k == "to", t["player"], t["fee"]["v"], any(P.same_player(t["player"], h) for h in HD.get(t["window"], ()))) for k in ("from", "to") if t[k]["id"]]
    out = []
    for c, s, i, p, v, hand in D:
        m = [r for r in R.get((c, s, i), []) if P.same_player(p, r["p"]) and r["f"]["v"]]; near = lambda r: abs(r["f"]["v"] - v) <= max(1.5, .4 * v)
        k = "ok" if any(near(r) and r["f"]["loan"] for r in m) else "bought" if any(near(r) for r in m) else "option" if any(r["f"]["loan"] for r in m) or v >= 3 else "small"
        out.append([k, c, s, p, v, bool(hand)])
    print(json.dumps(out))
def fix(season, player, L=[]):
    """None | "option" (forget the sum) | "bought" (the deal was a purchase)"""
    f = ROOT / "sources/not_loan_fees.json"
    if not L: L.append({(r["season"], fold(r["player"])): r["is"] for r in json.loads(f.read_text(encoding="utf-8"))} if f.exists() else {})
    return L[0].get((season, fold(player)))
def main():
    if len(sys.argv) > 1: return one()
    sys.stdout.reconfigure(encoding="utf-8"); L = {}; good = {("2020-21", "Álvaro Morata"), ("2021-22", "Álvaro Morata")}; N = collections.Counter()
    for k in LEAGUES:
        if not (ROOT / f"data/src/{k}/history.json").exists(): continue
        for r in json.loads(subprocess.run([sys.executable, __file__, "one"], env={**os.environ, "FM_LEAGUE": k, "PYTHONIOENCODING": "utf-8"}, capture_output=True, encoding="utf-8", check=True).stdout):
            N[k, r[0], "hand" if r[5] else "table"] += 1
            if r[5]: 
                if r[0] == "option": print("hand-read, look:", *r[1:5])
                continue
            if r[0] in ("ok",): good.add((r[2], r[3]))
            elif r[0] != "small": L.setdefault((r[2], r[3]), {"season": r[2], "player": r[3], "clubs": [], "is": r[0]}); L[r[2], r[3]]["clubs"].append(r[1]); L[r[2], r[3]]["is"] = "bought" if "bought" in (r[0], L[r[2], r[3]]["is"]) else r[0]
    f = ROOT / "sources/not_loan_fees.json"; old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    new = [r for k, r in L.items() if k not in good]; have = {(r["season"], r["player"]) for r in new}
    f.write_text(json.dumps(sorted(new + [r for r in old if (r["season"], r["player"]) not in have], key=lambda r: (r["season"], r["player"])), ensure_ascii=False, indent=0), encoding="utf-8"); print(*sorted(N.items()), sep="\n"); print(len(new), "new;", collections.Counter(r["is"] for r in new))
if __name__ == "__main__": main()
