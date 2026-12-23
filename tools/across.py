"""One deal, two leagues: a move between clubs of two covered leagues gets one id (`xd`) and one fee in both files.   py tools/across.py [--check]
The better supported fee wins: an official one, then one read by hand (sources/<league>/), then the one with more sources, then the league that was built first.
Run after parse_transfers.py and history.py of every league, before value_model.py. A side that lacks the deal gets it. League totals stay per league, so nothing is counted twice."""
import copy, hashlib, itertools, json, sys
import parse_transfers as P
from league import LEAGUES, ROOT, fold
ORDER = [k for k in ("laliga", "epl", "seriea", "bundesliga", "ligue1") if k in LEAGUES and (ROOT / f"data/src/{k}/transfers.json").exists()]
CLUB = {}
for k in ORDER:
    for c in LEAGUES[k]["clubs"]:
        for n in [c["rs"], c["wiki"], c["en"], *c.get("aliases", [])]: CLUB[P.ckey(n)] = CLUB[fold(n)] = (k, c["id"])
where = lambda n: CLUB.get(fold(n or "")) or CLUB.get(P.ckey(n or ""))
def hand(k, pat): return {fold(m["player"]) for f in (ROOT / f"sources/{k}").glob(pat) for m in json.loads(f.read_text(encoding="utf-8"))}
def main():
    sys.stdout.reconfigure(encoding="utf-8"); chk = "--check" in sys.argv
    T, H = ({k: json.loads((ROOT / f"data/src/{k}/{n}.json").read_text(encoding="utf-8")) for k in ORDER if (ROOT / f"data/src/{k}/{n}.json").exists()} for n in ("transfers", "history"))
    HT, HH = {k: hand(k, "transfer_fees*.json") for k in ORDER}, {k: hand(k, "history_fees*.json") for k in ORDER}; log = []; n = 0
    def carry(ids, a, b):
        for i in ids or []:
            if i not in b["sources"]: b["sources"][i] = a["sources"].get(i) or next(D["sources"][i] for D in (*T.values(), *H.values()) if i in D["sources"])
    val = lambda t: (t.get("fee") or {}).get("v")
    for a, b in itertools.permutations(ORDER, 2):                                      # this season and last: a's deal, b's club on the other side
        for t in T[a]["transfers"]:
            s = next((s for s in ("from", "to") if t[s].get("lg") == b), None); o = "to" if s == "from" else "from"
            if not s or t["type"] == "loan-end" or not t[o]["id"]: continue
            q = [x for x in T[b]["transfers"] if x["window"] == t["window"] and x["type"] != "loan-end" and P.same_player(x["player"], t["player"]) and (x[s]["id"] == t[s]["xid"])]
            if not q:
                x = copy.deepcopy(t); x[s] = {"name": next(c["rs"] for c in LEAGUES[b]["clubs"] if c["id"] == t[s]["xid"]), "id": t[s]["xid"], "country": LEAGUES[b]["country"]}
                x[o] = {"name": t[o]["name"], "id": None, "country": LEAGUES[a]["country"], "lg": a, "xid": t[o]["id"]}; x["pid"] = None; x["id"] = "x-" + t["id"]
                T[b]["transfers"].append(x); carry(x["src"] + ((x.get("fee") or {}).get("src") or []) + ((x.get("fee_max") or {}).get("src") or []), T[a], T[b]); q = [x]; log.append(f"added to {b}: {t['window']} {t['player']} {t['from']['name']} > {t['to']['name']}")
            x = q[0]; xd = t.get("xd") or x.get("xd") or "d-" + hashlib.sha1(f"{t['window']}{fold(t['player'])}".encode()).hexdigest()[:8]; t["xd"] = x["xd"] = xd
            if not x[o].get("xid") and not x[o]["id"]: x[o].update(name=t[o]["name"], lg=a, xid=t[o]["id"], country=LEAGUES[a]["country"])
            if t["type"] != x["type"]:
                w = "free" if {t["type"], x["type"]} & {"free", "release"} else "loan" if "loan" in (t["type"], x["type"]) else "transfer"; log.append(f"kind: {t['player']} {t['type']} / {x['type']} -> {w}"); t["type"] = x["type"] = w
            n += 1
            if val(t) == val(x) and bool(t.get("fee_max")) == bool(x.get("fee_max")): continue
            rank = lambda k, y: (val(y) is not None, (y.get("fee") or {}).get("kind") == "official", fold(y["player"]) in HT[k], bool(y.get("fee_max")), len((y.get("fee") or {}).get("src") or []), -ORDER.index(k))
            (k, w), (m, l) = sorted(((a, t), (b, x)), key=lambda z: rank(*z), reverse=True)
            log.append(f"fee: {t['window']} {t['player']} {k} {val(w)} over {m} {val(l)}")
            for f in ("fee", "fee_max", "note"):
                if f in w: l[f] = copy.deepcopy(w[f])
                else: l.pop(f, None)
            carry(((w.get("fee") or {}).get("src") or []) + ((w.get("fee_max") or {}).get("src") or []), T[k], T[m])
    for a in H:                                                                        # past seasons
        for c, ys in H[a]["clubs"].items():
            for y, r in ys.items():
                for d in r["deals"]:
                    w = where(d["o"]) if not d["oid"] else None
                    if not w or w[0] == a: continue
                    d["lg"], d["xid"] = w
                    z = H.get(w[0], {}).get("clubs", {}).get(w[1], {}).get(y)
                    if not z: continue
                    q = next((x for x in z["deals"] if x["in"] != d["in"] and P.same_player(x["p"], d["p"]) and (x["ty"] == "loan") == (d["ty"] == "loan") and (where(x["o"]) or [0, 0])[1] == c), None)
                    if not q:
                        if d["ty"] == "loan" and d["v"] is None: continue
                        n1 = f"{int(y[:4]) + 1}-{int(y[:4]) + 2 - 2000}"                       # agreed a season early: the other club already has it in the next one
                        late = [x["p"] for x in H[w[0]]["clubs"][w[1]].get(n1, {"deals": []})["deals"] if x["in"] != d["in"]] + ([x["player"] for x in T[w[0]]["transfers"] if x["to" if not d["in"] else "from"]["id"] == w[1] and x["window"] in ("2025-summer", "2026-winter")] if n1 == "2025-26" else [])
                        if d["ty"] != "loan" and any(P.same_player(p, d["p"]) for p in late): log.append(f"a season later at {w[1]}: {c} {y} {d['p']}"); continue
                        q = {**copy.deepcopy(d), "in": not d["in"], "o": next(x["rs"] for x in LEAGUES[a]["clubs"] if x["id"] == c), "oid": None, "lg": a, "xid": c}; z["deals"].append(q); carry(q.get("ref"), H[a], H[w[0]]); log.append(f"added to {w[0]} {w[1]} {y}: {d['p']} {d['v']}"); continue
                    if q["v"] == d["v"]: continue
                    rank = lambda k, x: (x["v"] is not None, bool(x["v"]), fold(x["p"]) in HH[k], len(x.get("ref") or []), -ORDER.index(k))
                    (k, b1), (m, l) = sorted(((a, d), (w[0], q)), key=lambda e: rank(*e), reverse=True)
                    if not (b1["v"] and l["v"] and abs(b1["v"] - l["v"]) < .06 * b1["v"]): log.append(f"past fee: {c} {y} {d['p']}: {k} {b1['v']} over {m} {l['v']}")
                    for f in ("v", "lo", "hi", "note", "ref"):
                        if f in b1: l[f] = copy.deepcopy(b1[f])
                        else: l.pop(f, None)
                    carry(b1.get("ref"), H[k], H[m])
    print("\n".join(log)); print("sides compared this season and last:", n)
    if chk: return
    for D, name in ((T, "transfers"), (H, "history")):
        for k, d in D.items(): (ROOT / f"data/src/{k}/{name}.json").write_text(json.dumps(d, ensure_ascii=False, **({"indent": 1} if name == "transfers" else {"separators": (",", ":")})), encoding="utf-8")
if __name__ == "__main__": main()
