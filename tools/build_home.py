"""The opening page's data, site/data/all.js: sums per league and club, money between the leagues, the biggest deals and every club's income, read from the built league files.   py tools/build_home.py
The sums follow X.sum / X.canFee in site/js/core.js; tests/test_home.py opens every league and compares."""
import json, re, sys
from league import LEAGUES, ROOT
FEE = {"transfer", "loan", "option"}
def read(k): return json.loads((ROOT / f"site/data/{k}.js").read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";"))
def season(w):
    m = re.search(r"(\d{4})(-\d\d)?", w or "")
    if not m: return ""
    s = int(m[1]) if "summer" in w or m[2] else int(m[1]) - 1
    return f"{s}-{str(s + 1)[2:]}"
val = lambda t: (t.get("fee") or {}).get("v")
can = lambda t: t["type"] in FEE or (val(t) or 0) > 0
def total(l):
    c = [t for t in l if can(t)]; k = [t for t in c if val(t) is not None]; s = {"known": len(k), "total": len(c), "loans": sum(val(t) is None and t["type"] == "loan" for t in c), "kinds": {}, "kind": "calc", "v": None}
    if not c: s["status"] = "none_listed"; return s
    if not k: s["status"] = "undisclosed"; return s
    v = lo = hi = 0
    for t in k:
        f = t["fee"]; v += f["v"]; lo += f["v"] if f.get("lo") is None else f["lo"]; hi += f["v"] if f.get("hi") is None else f["hi"]; s["kinds"][f["kind"]] = s["kinds"].get(f["kind"], 0) + 1
    if not hi and len(k) < len(c): s["status"] = "too_few"; return s
    s["v"] = round(v, 4)
    if hi - lo > .05: s["lo"], s["hi"] = round(lo, 4), round(hi, 4)
    return s
def seen(l):
    """What is known about each fee of these deals, for the coverage bars: how many by kind, and how many missing, loans apart."""
    c = [t for t in l if can(t)]; s = {"total": len(c), "kinds": {}, "loan": [0, 0], "move": [0, 0]}      # loan, move: [found, all]
    for t in c:
        g = s["loan" if t["type"] == "loan" else "move"]; g[1] += 1
        if val(t) is not None: g[0] += 1; k = t["fee"]["kind"]; s["kinds"][k] = s["kinds"].get(k, 0) + 1
    return s
def usual(l):
    """The middle and a high paid fee (nine in ten are lower), for loans and for other moves. The page asks with them what the missing fees could change."""
    def q(v): v = sorted(v); return {"n": len(v), "p50": round(v[len(v) // 2], 2), "p90": round(v[int(len(v) * .9)], 2)}
    paid = [t for t in l if can(t) and (val(t) or 0) > 0]
    return {"loan": q([val(t) for t in paid if t["type"] == "loan"]), "move": q([val(t) for t in paid if t["type"] != "loan"])}
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    live = [x["key"] for x in json.loads((ROOT / "site/data/leagues.js").read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";"))]
    D = {k: read(k) for k in live}; S = D[live[0]]["meta"]["season"]; LG = {c["id"]: k for k, d in D.items() for c in d["clubs"]}
    assert len(LG) == sum(len(d["clubs"]) for d in D.values()), "a club id in two leagues"
    side = lambda o: (o or {}).get("id") or ((o or {}).get("xid") if (o or {}).get("xid") in LG else None)
    clubs, leagues, once, src, pics = [], [], [], {}, []
    for k, d in D.items():
        T = [t for t in d["transfers"] if season(t["window"]) == S]
        leagues.append({"key": k, "o": total([t for t in T if t["to"].get("id")]), "i": total([t for t in T if t["from"].get("id")]), "seen": seen(T)})
        for c in d["clubs"]: clubs.append({"id": c["id"], "lg": k, "name": c["name"], "crest": c["crest"], "rank": c["rank"], "o": total([t for t in T if t["to"].get("id") == c["id"]]), "i": total([t for t in T if t["from"].get("id") == c["id"]])})
        for t in T:                                                                       # a deal between two leagues is in both files: it is taken from the buyer's
            a, b = side(t["from"]), side(t["to"])
            if t["to"].get("id") or not b: once.append((k, LG.get(a, "x"), LG.get(b, "x"), t))
    keys = live + ["x"]; flow = {b: {a: total([t for _, f, w, t in once if f == a and w == b]) for a in keys} for b in keys}
    def cite(d, f):
        for s in f.get("src") or []: src[s] = d["sources"][s]
    big = []
    for k, _, _, t in sorted((x for x in once if val(x[3])), key=lambda x: -val(x[3]))[:10]:
        d = D[k]; p = next((p for p in d["players"] if t.get("pid") and p["pid"] == t["pid"]), None); ph = t.get("ph") or (m[1] if p and (m := re.search(r"/(\d+)\.png", p.get("photo") or "")) else None)
        if isinstance(ph, str) and ph.startswith("c"): pics.append(d["pics"][int(ph[1:])]); ph = f"c{len(pics) - 1}"
        cite(d, t["fee"]); cite(d, t.get("fee_max") or {}); end = lambda o: {"name": o["name"], "id": side(o)}
        big.append({"id": t["id"], "lg": k, "date": t.get("date"), "window": t["window"], "player": t["player"], "pid": t.get("pid"), "ph": ph, "type": t["type"], "from": end(t["from"]), "to": end(t["to"]), "fee": t["fee"], "fee_max": t.get("fee_max"), "src": t["fee"]["src"]})
    fin = {}
    for d in D.values():
        for c, ys in d["finance"]["clubs"].items():
            for y, m in ys.items():
                f = m.get("revenue")
                if f and f.get("v") is not None: fin.setdefault(c, {})[y] = {"revenue": f}; cite(d, f)
    src["v-own"] = D[live[0]]["sources"]["v-own"]
    out = {"meta": {"league": "all", "season": S, "built": max(d["meta"]["built"] for d in D.values()), "name": {"en": "Big five", "the": "the big five leagues", "he": "חמש הליגות הגדולות"}, "kinds": ["official", "press", "tm", "estimate", "calc"]},
           "clubs": clubs, "transfers": big, "finance": {"clubs": fin}, "pics": pics, "sources": src, "all": {"leagues": leagues, "flow": flow, "once": total([t for *_, t in once]), "seen": seen([t for *_, t in once]), "usual": usual([t for *_, t in once])}}
    f = ROOT / "site/data/all.js"; f.write_text("// GENERATED by tools/build_home.py\nwindow.FM=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print("all.js", round(f.stat().st_size / 1024), "KB; spent", [(x["key"], round(x["o"]["v"])) for x in leagues], "; deals", out["all"]["once"]["total"])
if __name__ == "__main__": main()
