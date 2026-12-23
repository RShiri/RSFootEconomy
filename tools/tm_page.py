"""A league's transfer page saved by hand from Transfermarkt (private/tm_pages/<league>_<year>.htm, git-ignored) compared with our deals.   py tools/tm_page.py [--list]
Internal check only: its figures are printed, never written to the site or to data/."""
import collections, html, json, re, sys
import parse_transfers as P
from league import CLUBS, KEY, L as LG, ROOT, SRC, fold
def cells(r): return re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", r, re.S)
def txt(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()
def fee(s):
    s = txt(s); m = re.search(r"€\s*([\d.,]+)\s*(m|k)?", s, re.I)
    loan = bool(re.search("loan", s, re.I))
    return {"txt": s, "loan": loan, "v": round(float(m[1].replace(",", "")) * {"m": 1, "k": .001}.get((m[2] or "").lower(), 1e-6), 3) if m else 0 if re.search("free", s, re.I) else None}
def read(year):
    t = (ROOT / f"private/tm_pages/{KEY}_{year}.htm").read_text(encoding="utf-8", errors="replace"); out = []
    ids = {c["tm"]: c["id"] for c in LG["clubs"]}
    for b in re.split(r'(?=<h2[^>]*class="[^"]*content-box-headline)', t)[1:]:
        m = re.search(r"/verein/(\d+)", b[:3000]); c = ids.get(int(m[1])) if m else None
        if not c: continue
        for tb in re.findall(r"<table.*?</table>", b, re.S):
            hd = txt(tb[:2500]); inn = hd.lower().startswith("in"); 
            for r in re.findall(r"<tr.*?</tr>", tb, re.S):
                p = re.search(r'title="([^"]+)"[^>]*href="[^"]*/profil/spieler/(\d+)', r) or re.search(r'href="[^"]*/profil/spieler/(\d+)[^"]*"[^>]*title="([^"]+)"', r)
                if not p: continue
                a, k = (p[1], p[2]) if not p[1].isdigit() else (p[2], p[1]); q = cells(r); o = re.findall(r'title="([^"]*)"[^>]*href="[^"]*/verein/', q[-2] + q[-3]) if len(q) > 3 else []
                out.append({"club": c, "in": inn, "p": html.unescape(a), "tm": int(k), "o": html.unescape(o[0]) if o else txt(q[-2]), "f": fee(q[-1])})
    return out
def main():
    sys.stdout.reconfigure(encoding="utf-8"); Y = 2025 if "--last" in sys.argv else 2026; R = read(Y); T = json.loads((SRC / "transfers.json").read_text(encoding="utf-8"))["transfers"]
    print(len(R), "rows;", collections.Counter((r["club"]) for r in R).most_common(3), collections.Counter(re.sub(r"[\d.,]+", "#", r["f"]["txt"]) for r in R).most_common(12))
    n = collections.Counter(); fill, diff, absent = [], [], []
    for r in R:
        if re.search(r"end of loan", r["f"]["txt"], re.I): continue
        t = next((t for t in T if t["window"] in (f"{Y}-summer", f"{Y + 1}-winter") and t["to" if r["in"] else "from"]["id"] == r["club"] and t["type"] != "loan-end" and P.same_player(t["player"], r["p"])), None); v = r["f"]["v"]
        if not t: n["not in ours"] += 1; absent.append(f"{r['club']} {'in' if r['in'] else 'out'} {r['p']} {r['o']} {r['f']['txt']}"); continue
        o = (t.get("fee") or {}).get("v") if (t.get("fee") or {}).get("kind") != "tm" else None
        if o is None and v is not None: n["they have it"] += 1; fill.append(f"{r['club']} {'in' if r['in'] else 'out'} {r['p']} {r['f']['txt']} ({t['type']})")
        elif o is None: n["both unknown"] += 1
        elif v is None: n["only ours"] += 1
        elif abs(o - v) > max(.6, .15 * o): n["differ"] += 1; diff.append(f"{r['club']} {r['p']}: ours {o}, theirs {v} {r['f']['txt']}")
        else: n["agree"] += 1
    print(dict(n))
    if "--list" in sys.argv: [print("\n" + a + "\n  " + "\n  ".join(sorted(b))) for a, b in (("fills", fill), ("differ", diff), ("not in ours", absent))]
def past():
    """past seasons: what the pages have and we lack -> private/work/<league>_tm_past.txt (names only)"""
    sys.stdout.reconfigure(encoding="utf-8"); H = json.loads((SRC / "history.json").read_text(encoding="utf-8"))["clubs"]; W = []; tot = collections.Counter(); far = []
    for y in range(2020, 2025):
        if not (ROOT / f"private/tm_pages/{KEY}_{y}.htm").exists(): print("no page for", y); continue
        s = f"{y}-{str(y + 1)[2:]}"; n = collections.Counter()
        for r in read(y):
            v = r["f"]["v"]
            if not v: continue
            q = next((d for d in H.get(r["club"], {}).get(s, {}).get("deals", []) if d["in"] == r["in"] and P.same_player(d["p"], r["p"])), None); loan = r["f"]["loan"]
            if q is None or not q["v"] or q.get("tm"): n["loan fee missing" if loan else "fee missing" if q else "deal missing"] += 1; W.append((-v, f"{r['club']} | {s} | {'in' if r['in'] else 'out'} | {q['p'] if q else r['p']} | {r['o']}" + (" | loan fee" if loan else "") + ("" if q else " | (not in our list)")))
            elif abs(q["v"] - v) > max(3, .25 * v): n["far"] += 1; far.append(f"{r['club']} {s} {q['p']}: ours {q['v']}, theirs {v}")
            else: n["agree"] += 1
        print(s, dict(n)); tot += n
    print(dict(tot)); (ROOT / f"private/work/{KEY}_tm_past.txt").write_text("\n".join(x for _, x in sorted(W)), encoding="utf-8")
    if "--list" in sys.argv: print("\n".join(far))
if __name__ == "__main__": past() if "--past" in sys.argv else main()
