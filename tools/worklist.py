"""What the pages saved by hand have a fee for and we do not, for people who look for sources: names only, biggest first.   py tools/worklist.py [least=1.0]
-> private/work/<league>_todo_now.txt (this season and last), <league>_todo_past.txt. No figure is written: each must come from a source of its own."""
import json, sys
import parse_transfers as P, tm_page as M
from league import KEY, ROOT, SRC
def main():
    sys.stdout.reconfigure(encoding="utf-8"); least = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
    T = json.loads((SRC / "transfers.json").read_text(encoding="utf-8"))["transfers"]; H = json.loads((SRC / "history.json").read_text(encoding="utf-8"))["clubs"]; now, past, seen = [], [], set()
    for y in range(2020, 2027):
        if not (ROOT / f"private/tm_pages/{KEY}_{y}.htm").exists(): print("no page for", y); continue
        s = f"{y}-{str(y + 1)[2:]}"
        for r in M.read(y):
            v = r["f"]["v"]
            if not v or v < least: continue
            if y >= 2025:
                q = next((t for t in T if t["window"] in (f"{y}-summer", f"{y + 1}-winter") and t["to" if r["in"] else "from"]["id"] == r["club"] and t["type"] != "loan-end" and P.same_player(t["player"], r["p"])), None)
                if q and (q.get("fee") or {}).get("v") is not None and q["fee"].get("kind") != "tm": continue
                nm = q["player"] if q else r["p"]
            else:
                q = next((d for d in H.get(r["club"], {}).get(s, {}).get("deals", []) if d["in"] == r["in"] and P.same_player(d["p"], r["p"])), None)
                if q and q["v"] and not q.get("tm"): continue
                nm = q["p"] if q else r["p"]
            k = (s, P.fold(r["p"])) if hasattr(P, "fold") else (s, r["p"])
            if k in seen: continue
            seen.add(k); (now if y >= 2025 else past).append((-v, f"{s} | {nm} | {r['club']} | {'in from' if r['in'] else 'out to'} {r['o']}" + (" | loan fee" if r["f"]["loan"] else "") + ("" if q else " | not in our list")))
    for n, L in (("now", now), ("past", past)): (ROOT / f"private/work/{KEY}_todo_{n}.txt").write_text("\n".join(x for _, x in sorted(L)), encoding="utf-8"); print(KEY, n, len(L), "of them 5m+:", sum(-v >= 5 for v, _ in L), "loans:", sum("loan fee" in x for _, x in L))
if __name__ == "__main__": main()
