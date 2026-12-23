"""Adds the sell-on shares found in the second search (sources/sellon_extra.json) to data/src/clauses.json. Safe to run again.   py tools/add_sellon.py
A share already there is only filled in where its percentage was unknown; nothing is overwritten."""
import json, sys
import parse_transfers as P
from build import CLUBS, ROOT, fold
def main():
    sys.stdout.reconfigure(encoding="utf-8"); f = ROOT / "data/src/clauses.json"; D = json.loads(f.read_text(encoding="utf-8")); X = json.loads((ROOT / "sources/sellon_extra.json").read_text(encoding="utf-8"))
    R = json.loads((ROOT / "data/src/rsoccer.json").read_text(encoding="utf-8"))["players"]
    def src(l):
        o = []
        for s in l: k = P.source(s["title"], s["publisher"], s["url"], s.get("date")); D["sources"][k] = P.SOURCES[k]; o.append(k)
        return o
    for x in X["shares"]:
        if x["holder_id"] not in CLUBS: print("holder?", x["player"]); continue
        cid = x.get("club_id"); p = next((p for p in D["players"] if P.same_player(p["player"], x["player"]) and (p["club"] == cid or not cid and p["club"] not in CLUBS)), None)
        if not p:
            pid = None
            if cid:
                q = [r for r in R if r["club"] == cid and P.same_player(r["name"], x["player"])]
                if len(q) != 1: print("not in the squad of", cid, x["player"]); continue
                pid = q[0]["pid"]
            p = {"pid": pid, "player": q[0]["name"] if cid else x["player"], "club": cid or x["club"], "contract_until": None, "release": None, "release_notes": None, "buyback": [], "sellon": []}; D["players"].append(p)
        s = src(x["src"]); pct = {"v": x["pct"], "kind": x.get("kind", "press") if x["pct"] is not None else None, "date": x["date"], "src": s}
        if x.get("lo") is not None: pct.update(lo=x["lo"], hi=x["hi"])
        if x["pct"] is None: pct["status"] = "undisclosed"
        if x.get("note"): pct["note"] = x["note"]
        o = next((b for b in p["sellon"] if b.get("holder_id") == x["holder_id"]), None)
        if o is None: p["sellon"].append({"holder": P.EN[x["holder_id"]], "holder_id": x["holder_id"], "pct": pct, "basis": x["basis"], "note": None}); print("added", x["holder_id"], x["player"], x["pct"])
        elif (o.get("pct") or {}).get("v") is None and x["pct"] is not None: o.update(pct=pct, basis=x["basis"]); print("filled", x["holder_id"], x["player"], x["pct"])
        else: print("kept as it was", x["holder_id"], x["player"], (o.get("pct") or {}).get("v"), "new says", x["pct"], x["basis"])
    f.write_text(json.dumps(D, ensure_ascii=False, indent=1), encoding="utf-8")
if __name__ == "__main__": main()
