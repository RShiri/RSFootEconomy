"""What each of the 20 clubs would get from players it has already sold, if they were sold today at our value.   py tools/future_sales.py
A share of the fee = percentage x value. A share of the profit = percentage x (value - what the present club paid), never below zero; without a known price paid it is not
calculated. No chance of a sale is included. Writes data/src/future.json."""
import json, sys
from league import CLUBS, HAND, ROOT, SRC, fold
import build; L = build.load                                                   # clauses may be in two parts
def r2(x): return round(x, 1) if x >= 1 else round(x, 2)
OTHER = {}
def other(k):
    if k not in OTHER:
        f, g = ROOT / f"data/src/{k}/values.json", ROOT / f"data/src/{k}/rsoccer.json"
        OTHER[k] = (json.loads(f.read_text(encoding="utf-8"))["values"], json.loads(g.read_text(encoding="utf-8"))["players"]) if f.exists() else None
    return OTHER[k]
def main():
    where = build.clubs()
    sys.stdout.reconfigure(encoding="utf-8"); V, C, T = L("values"), L("clauses"), L("transfers")["transfers"]; R = {p["pid"]: p for p in L("rsoccer")["players"]}; out, back = {}, {}
    f = HAND / "sellon_extra.json"; PAID = {(fold(x["player"]), x["holder_id"]): x["v"] for x in (json.loads(f.read_text(encoding="utf-8"))["paid"] if f.exists() else [])}
    H = L("history")["clubs"]
    for p in C["players"]:
        n = fold(p["player"]); e = V["values"].get(str(p.get("pid"))) if p["club"] in CLUBS else V["elsewhere"].get(n)
        if p["club"] not in CLUBS and (w := where(p["club"])) and (o := other(w[0])):      # at a club of another league here: the value that league's pages show
            z = [r["pid"] for r in o[1] if fold(r["name"]) == n and r["club"] == w[1] and r["pid"] in o[0]]; e = o[0][z[0]] if len(z) == 1 else e
        if not e:                                                                       # sold this season, so still valued inside his old squad
            z = [r["pid"] for r in R.values() if fold(r["name"]) == n and r["pid"] in V["values"]]; e = V["values"][z[0]] if len(z) == 1 else None
        for b in p.get("sellon") or []:
            h = b.get("holder_id")
            if h not in CLUBS: continue
            q, why, f, paid, tm = b.get("pct") or {}, None, None, None, False
            if q.get("v") is None: why = "no_pct"
            elif not e: why = "no_value"
            elif b.get("basis") == "profit":
                k = [t for t in T if fold(t["player"]) == n and (t["from"].get("id") == h) and (t.get("fee") or {}).get("v")]
                paid = k[-1]["fee"]["v"] if k else PAID.get((n, h)); tm = bool(k) and k[-1]["fee"].get("kind") == "tm"
                if paid is None:                                                        # sold in an earlier season
                    z = [(d["v"], bool(d.get("tm"))) for y in sorted(H.get(h, {})) for d in H[h][y]["deals"] if not d["in"] and fold(d["p"]) == n and d["ty"] == "transfer" and d["v"]]; paid, tm = z[-1] if z else (None, False)
                if paid is None: why = "no_paid"
            if not why:
                lo, hi = q.get("lo") or q["v"], q.get("hi") or q["v"]; g = lambda v, x: max(0, v - (paid or 0)) * x / 100
                f = {"v": r2(g(e["v"], q["v"])), "lo": r2(g(e["lo"], lo)), "hi": r2(g(e["hi"], hi)), "kind": "estimate", "date": e["date"], "src": list(dict.fromkeys(["v-own"] + q["src"])),
                     "note": {"en": f"{q['v']:g}% of " + (f"the profit over the €{paid:g}m paid" + (" (Transfermarkt's figure)" if tm else "") if paid else "the fee") + f", if sold today at our value (€{e['v']:g}m, range {e['lo']:g}-{e['hi']:g}). The chance that he is sold is not included.",
                              "he": f"{q['v']:g}% " + (f"מהרווח מעל {paid:g} מ׳ אירו ששולמו" + (" (לפי Transfermarkt)" if tm else "") if paid else "מסכום המכירה") + f", אם יימכר היום לפי השווי שלנו ({e['v']:g} מ׳ אירו, טווח {e['lo']:g}-{e['hi']:g}). הסיכוי שיימכר לא נכלל."}}
            out.setdefault(h, []).append({"player": p["player"], "pid": p.get("pid"), "club": p["club"], "pct": q.get("v"), "basis": b.get("basis"), "get": f, "why": why})
        for b in p.get("buyback") or []:                                                # the right to buy him back: worth the gap between our value and the agreed price
            h, q = b.get("holder_id"), b.get("fee") or {}
            if h not in CLUBS or (b.get("until") and str(b["until"])[:4] < "2026"): continue
            g = None
            if q.get("v") is not None and e:
                hi = q["v"] if q.get("hi") is None else q["hi"]; lo = q["v"] if q.get("lo") is None else q["lo"]
                g = {"v": r2(max(0, e["v"] - q["v"])), "lo": r2(max(0, e["lo"] - hi)), "hi": r2(max(0, e["hi"] - lo)), "kind": "estimate", "date": e["date"], "src": list(dict.fromkeys(["v-own"] + (q.get("src") or []))),
                     "note": {"en": f"It may buy him back for €{q['v']:g}m; our value is €{e['v']:g}m (range {e['lo']:g}-{e['hi']:g}). This is the gap between them. Nothing is included for the chance that it does.",
                              "he": f"המועדון רשאי לקנות אותו חזרה ב־{q['v']:g} מ׳ אירו, והשווי שלנו הוא {e['v']:g} מ׳ אירו (טווח {e['lo']:g}-{e['hi']:g}). זה הפער ביניהם. הסיכוי שזה יקרה לא נכלל."}}
            back.setdefault(h, []).append({"player": p["player"], "pid": p.get("pid"), "club": p["club"], "fee": q.get("v"), "get": g, "why": None if g else "no_price" if q.get("v") is None else "no_value"})
    for h, l in sorted(out.items()): l.sort(key=lambda x: -(x["get"] or {"v": -1})["v"]); print(h, [(x["player"], x["get"]["v"], x["get"]["lo"], x["get"]["hi"]) if x["get"] else (x["player"], x["why"]) for x in l])
    (SRC / "future.json").write_text(json.dumps({"clubs": out, "buyback": back}, ensure_ascii=False, indent=0), encoding="utf-8")
if __name__ == "__main__": main()
