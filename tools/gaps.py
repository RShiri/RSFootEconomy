"""Past deals that had a fee (the private dataset says so) but have none in our data -> private/work/<league>_history.txt, names only.   py tools/gaps.py [min, EUR m]
Also prints deals of ours far from the dataset, and possible duplicates. Internal check: the dataset's figures are never written."""
import difflib, json, sys
import pandas as pd
import parse_transfers as P
from league import CLUBS, KEY, L as LG, ROOT, SRC, fold
def main():
    sys.stdout.reconfigure(encoding="utf-8"); low = float(sys.argv[1]) * 1e6 if len(sys.argv) > 1 else 1e6
    N = {c["id"]: c["tm"] for c in LG["clubs"]}; T = pd.read_csv(ROOT / "private/tm/transfers.csv.gz"); T = T[T.transfer_fee > 0]; A = json.loads((SRC / "history.json").read_text(encoding="utf-8"))["clubs"]; W, far, dup = [], [], []
    for c in A:
        for y, h in A[c].items():
            t = T[T.transfer_season == y[2:4] + "/" + y[5:]]
            for i, col, o in ((True, "to_club_id", "from_club_name"), (False, "from_club_id", "to_club_name")):
                for r in t[t[col] == N[c]].itertuples():
                    q = next((d for d in h["deals"] if d["in"] == i and P.same_player(d["p"], r.player_name)), None); v = r.transfer_fee / 1e6
                    if q is None: q = next((d for d in h["deals"] if d["in"] == i and difflib.SequenceMatcher(None, fold(d["p"]), fold(r.player_name)).ratio() > .72), None)
                    if (q is None or q["v"] is None or q["v"] == 0) and r.transfer_fee >= low: W.append((v, f"{c} | {y} | {'in' if i else 'out'} | {q['p'] if q else r.player_name} | {getattr(r, o)}" + ("" if q else " | (not in our list)")))
                    elif q and q["v"] and abs(q["v"] - v) > max(4, .35 * v): far.append(f"{c} {y} {q['p']}: ours {q['v']}, dataset {v:.1f}")
            D = h["deals"]
            for k, x in enumerate(D):
                for z in D[k + 1:]:
                    if x["in"] == z["in"] and x["ty"] == z["ty"] and x["o"] == z["o"] and fold(x["p"]).split()[-1:] == fold(z["p"]).split()[-1:]: dup.append(f"{c} {y} {x['p']} {x['v']} / {z['p']} {z['v']}")
    W.sort(reverse=True); out = ROOT / f"private/work/{KEY}_history.txt"; out.parent.mkdir(parents=True, exist_ok=True); out.write_text("\n".join(w for _, w in W), encoding="utf-8")
    print("to search:", len(W)); print("far apart:", *far, sep="\n  "); print("duplicates?", *dup, sep="\n  ")
if __name__ == "__main__": main()
