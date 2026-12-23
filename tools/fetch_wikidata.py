"""Birth dates of the squad players from Wikidata (CC0), matched by accent-insensitive name among footballers born 1984-2011.
A name shared by several footballers is kept only if exactly one of them has the player's club. Writes sources/wikidata_births.json."""
import json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from league import HAND, L as LG, SRC, fold
ROOT = Path(__file__).resolve().parent.parent
UA = "RSFootEconomy/0.1 (non-commercial football statistics; low volume)"
def sparql(q):
    r = urllib.request.Request("https://query.wikidata.org/sparql", data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(),
                               headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
    for i in range(4):
        try: return json.load(urllib.request.urlopen(r, timeout=70))["results"]["bindings"]
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500: raise
            time.sleep(int(e.headers.get("Retry-After") or 0) or 10 * (i + 1))
    raise SystemExit("Wikidata did not answer")
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    R = json.loads((SRC / "rsoccer.json").read_text(encoding="utf-8"))
    club = {c["id"]: c["name"]["en"] for c in R["clubs"]}; out, P = {}, R["players"]
    for i in range(0, len(P), 60):
        part = P[i:i + 60]
        vals = " ".join(json.dumps(p["name"], ensure_ascii=False) + "@" + l for p in part for l in ("en", {"ESP": "es", "ITA": "it", "GER": "de", "FRA": "fr"}.get(LG["country"], "en-gb")))
        rows = sparql("SELECT DISTINCT ?p ?n ?b ?prec ?tl WHERE { VALUES ?n { " + vals + " } ?p rdfs:label|skos:altLabel ?n ; wdt:P106 wd:Q937857 ; p:P569/psv:P569 [wikibase:timeValue ?b; wikibase:timePrecision ?prec] ."
                      " FILTER(YEAR(?b)>1983) OPTIONAL { ?p wdt:P54 ?t . ?t rdfs:label ?tl FILTER(LANG(?tl)='en') } }")
        by = {}
        for r in rows:
            e = by.setdefault(fold(r["n"]["value"]), {}).setdefault(r["p"]["value"].rsplit("/", 1)[1], {"b": r["b"]["value"][:10], "prec": int(r["prec"]["value"]), "t": set()})
            if "tl" in r: e["t"].add(fold(r["tl"]["value"]))
        for p in part:
            c = by.get(fold(p["name"]), {}); key = fold(club[p["club"]]).split()[-1] if p["club"] != "athletic" else "athletic"
            inclub = {q: e for q, e in c.items() if any(key in t for t in e["t"])}
            pick = inclub if len(inclub) == 1 else {}
            how = "name+club"
            if not pick and len(c) == 1: pick, how = c, "name only"
            if pick:
                q, e = next(iter(pick.items()))
                if e["prec"] >= 11: out[p["pid"]] = {"name": p["name"], "born": e["b"], "q": q, "match": how}
        time.sleep(1)
    (HAND / "wikidata_births.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    from collections import Counter
    print(len(out), "of", len(P), Counter(o["match"] for o in out.values()))
    print("missing with 500+ min:", ", ".join(p["name"] + " (" + p["club"] + ")" for p in P if p["pid"] not in out and p["min"] > 500))
if __name__ == "__main__": main()
