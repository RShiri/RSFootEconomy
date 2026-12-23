"""Freely licensed pictures (Wikimedia Commons) for people FotMob's ids don't cover.   py tools/commons.py
Right person: the name is followed through the link the Wikipedia season page or transfer list itself gives, to that article's Wikidata item and its picture (P18).
A name with links to two different articles is skipped. sources/commons.json: {article: {file, thumb, author, licence, page, born} | null}."""
import collections, html, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from league import HAND, KEY, ROOT, SRC, WP, fold
import parse_transfers as P
UA = "RSFootEconomy/0.1 (non-commercial football statistics; low volume)"
OUT = ROOT / "sources/commons.json"
def api(host, **q):
    r = urllib.request.Request(f"https://{host}/w/api.php", data=urllib.parse.urlencode({"format": "json", "formatversion": 2, **q}).encode(), headers={"User-Agent": UA})
    for i in range(7):
        try: d = json.load(urllib.request.urlopen(r, timeout=60)); time.sleep(1.5); return d
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500: raise
            w = max(int(e.headers.get("Retry-After") or 0), 20 * (i + 1)); print("HTTP", e.code, "waiting", w, flush=True); time.sleep(w)
    raise SystemExit("no answer from " + host)
def links():
    """folded name -> {article}: every [[link]] on the saved English pages"""
    L = collections.defaultdict(lambda: collections.defaultdict(set))
    for f in WP.glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8")); t = d.get("wikitext") or d.get("text") or ""
        for a, b in re.findall(r"\[\[([^\]|#:]+)(?:#[^\]|]*)?(?:\|([^\]]+))?\]\]", t):
            a = html.unescape(a).replace("_", " ").strip(); a = a[:1].upper() + a[1:]; L[P.TK(b or a)][a].add(fold(d["title"])); L[P.TK(a)][a].add(fold(d["title"]))
        for a, b in re.findall(r"\{\{(?:sortname|Sortname|sort name)\|([^|}]+)\|([^|}]+)", t): L[fold(a + " " + b)][f"{a.strip()} {b.strip()}"].add(fold(d["title"]))
    return L
def main():
    sys.stdout.reconfigure(encoding="utf-8"); L = links(); C = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    need = [l.split(" | ") for l in (ROOT / f"private/work/{KEY}_nophoto.txt").read_text(encoding="utf-8").splitlines()]
    names, clubs, one, two = {}, collections.defaultdict(set), {}, []
    for r in need: names[P.TK(r[0])] = r[0]; clubs[P.TK(r[0])] |= {P.ckey(c) for c in r[1].split(" / ")}
    for n in names:
        a = L.get(n) or {}
        if len(a) > 1: a = {x: g for x, g in a.items() if any(c and set(c.split()) <= set(t.split()) for c in clubs[n] for t in g)}     # the article linked from this club's own season page
        if len(a) > 1 and len({re.sub(r" (?:footballer|soccer|born \d+).*", "", fold(x)) for x in a}) == 1: a = [max(a, key=lambda x: len(a[x]))]                       # Sadio Mané / Sadio Mane: one article, two spellings
        if len(a) == 1: one[n] = next(iter(a))
        elif len(L.get(n) or {}) > 1: two.append(names[n])
    print(len(names), "names,", len(one), "with one article,", len(two), "with several:", two[:12]); ask = sorted({a for a in one.values() if a not in C}); Q = {}
    for i in range(0, len(ask), 50):
        d = api("www.wikidata.org", action="wbgetentities", sites="enwiki", titles="|".join(ask[i:i + 50]), props="claims|sitelinks", sitefilter="enwiki", **({"normalize": 1} if len(ask[i:i + 50]) == 1 else {}))
        for e in d["entities"].values() if isinstance(d["entities"], dict) else d["entities"]:
            if "claims" not in e: continue
            v = lambda p: [s["mainsnak"]["datavalue"]["value"] for s in e["claims"].get(p, []) if "datavalue" in s["mainsnak"]]
            if "Q937857" not in [x["id"] for x in v("P106")]: continue                      # a footballer, or nothing
            Q[e["sitelinks"]["enwiki"]["title"]] = {"q": e["id"], "file": next(iter(v("P18")), None), "born": next((x["time"][1:11] for x in v("P569")), None)}
    F = sorted({r["file"] for r in Q.values() if r["file"]}); I = {}
    for i in range(0, len(F), 50):
        d = api("commons.wikimedia.org", action="query", titles="|".join("File:" + x for x in F[i:i + 50]), prop="imageinfo", iiprop="url|extmetadata", iiurlwidth=160, iiextmetadatafilter="Artist|LicenseShortName|LicenseUrl")
        norm = {n["to"]: n["from"] for n in d["query"].get("normalized", [])}
        for p in d["query"]["pages"]:
            if not p.get("imageinfo"): continue
            x = p["imageinfo"][0]; m = lambda k: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x["extmetadata"].get(k, {}).get("value", "")))).strip()
            I[norm.get(p["title"], p["title"])[5:].replace("_", " ")] = {"thumb": x["thumburl"], "page": x["descriptionurl"], "author": m("Artist")[:80], "licence": m("LicenseShortName")}
    for a in ask: q = Q.get(a); C[a] = {**q, **I[q["file"].replace("_", " ")]} if q and q["file"] and q["file"].replace("_", " ") in I else None
    OUT.write_text(json.dumps(C, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    pn = HAND / "articles.json"; old = json.loads(pn.read_text(encoding="utf-8")) if pn.exists() else {}; one = {**old, **one}; pn.write_text(json.dumps(one, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    print("asked", len(ask), "footballers", len(Q), "with a picture", len(I), "; pictures for", sum(bool(C.get(a)) for a in one.values()), "of", len(names))
if __name__ == "__main__": main()
