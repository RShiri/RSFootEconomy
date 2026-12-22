"""Download the Wikipedia pages this site reads, as wikitext, through the public MediaWiki API (allowed for bots; text is CC BY-SA 4.0).
Each page is saved with its revision id and time, so every figure can point at the exact version it came from.
  py tools/fetch_wikipedia.py            pages whose revision changed
"""
import json, sys, time, urllib.parse, urllib.request
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / "sources" / "wikipedia"
UA = "FootMoney/0.1 (non-commercial football statistics; low volume)"   # no personal details, on purpose
NAT = ["Spanish"]   # the demo league; add "English", "Italian", "German", "French" when the scope grows
PAGES = [f"List of {n} football transfers {w}" for n in NAT for w in
         ("summer 2026", "winter 2025–26", "summer 2025", "winter 2026–27")] + [
         "Deloitte Football Money League", "List of most expensive association football transfers"]

def api(**q):
    q.update(format="json", formatversion="2", action="query", maxlag="5")
    r = urllib.request.Request("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(q), headers={"User-Agent": UA})
    return json.load(urllib.request.urlopen(r, timeout=60))

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for t in PAGES:
        d = api(titles=t, redirects="1", prop="revisions", rvprop="ids|timestamp|content", rvslots="main")
        p = d["query"]["pages"][0]
        if p.get("missing"):
            print("missing ", t); continue
        rev = p["revisions"][0]
        rec = {"title": p["title"], "asked": t, "revid": rev["revid"], "timestamp": rev["timestamp"],
               "url": f"https://en.wikipedia.org/w/index.php?oldid={rev['revid']}", "text": rev["slots"]["main"]["content"]}
        f = OUT / (t.replace("–", "-").replace(" ", "_") + ".json")
        f.write_text(json.dumps(rec, ensure_ascii=False, indent=0), encoding="utf-8")
        print("saved   ", t, "->", p["title"], rev["timestamp"], len(rec["text"]))
        time.sleep(1)
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); main()
