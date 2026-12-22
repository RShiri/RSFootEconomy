"""Download the Wikipedia pages this site reads, as wikitext, through the public MediaWiki API (allowed for bots; text is CC BY-SA 4.0).
Each page is saved with its revision id and time, so every figure can point at the exact version it came from.
  py tools/fetch_wikipedia.py                   every page below
  py tools/fetch_wikipedia.py --missing         only pages not saved yet
  py tools/fetch_wikipedia.py --title "A" "B"   these pages
  py tools/fetch_wikipedia.py --search "words"  titles that match (nothing is saved)
Slow on purpose: 8 titles a request, 6 s between requests; a 429 / 503 waits for Retry-After (or 60 s, doubled each time).
"""
import json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / "sources" / "wikipedia"
UA = "RSFootEconomy/0.1 (non-commercial football statistics; low volume)"   # no personal details, on purpose
PAUSE, BATCH, TRIES = 6, 8, 5
WINDOWS = ("summer 2026", "winter 2025–26", "summer 2025")
CLUB = ["Deportivo Alavés", "Athletic Bilbao", "Atlético Madrid", "FC Barcelona", "Real Betis", "RC Celta de Vigo", "Deportivo de A Coruña", "Elche CF",
        "RCD Espanyol", "Getafe CF", "Levante UD", "Málaga CF", "CA Osasuna", "Racing de Santander", "Rayo Vallecano", "Real Madrid CF",
        "Real Sociedad", "Sevilla FC", "Valencia CF", "Villarreal CF"]
PAGES = [f"List of {n} football transfers {w}" for n in ("Spanish", "English", "Italian", "German", "French") for w in WINDOWS] + ["List of Segunda División football transfers summer 2025"] + [
         f"{y} {c} season" for y in ("2026–27", "2025–26") for c in CLUB] + [
         "Deloitte Football Money League", "List of most expensive association football transfers"]
_last = 0.0

def api(**q):
    global _last
    q.update(format="json", formatversion="2", action="query", maxlag="5")
    r = urllib.request.Request("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(q), headers={"User-Agent": UA})
    wait = 60
    for n in range(TRIES):
        time.sleep(max(0, _last + PAUSE - time.time())); _last = time.time()
        try:
            with urllib.request.urlopen(r, timeout=90) as x: d = json.load(x)
            if (d.get("error") or {}).get("code") != "maxlag": return d
            pause = 10
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503): raise
            ra = e.headers.get("Retry-After") or ""
            pause = max(int(ra) if ra.isdigit() else 0, wait); wait *= 2
            print(f"HTTP {e.code}: waiting {pause} s (Retry-After: {ra or 'none'})", flush=True)
            if pause > 900: sys.exit("asked to wait too long; run again later")
        time.sleep(pause)
    sys.exit("Wikipedia keeps refusing; run again later")

def path(t): return OUT / (t.replace("–", "-").replace("/", "-").replace(" ", "_") + ".json")

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    a = sys.argv[1:]
    if a[:1] == ["--search"]:
        for h in api(list="search", srsearch=" ".join(a[1:]), srlimit="30", srprop="size|timestamp")["query"]["search"]: print(h["title"], h["size"])
        return
    pages = a[1:] if a[:1] == ["--title"] else [t for t in PAGES if a[:1] != ["--missing"] or not path(t).exists()]
    for i in range(0, len(pages), BATCH):
        todo = pages[i:i + BATCH]
        while todo:
            d = api(titles="|".join(todo), redirects="1", prop="revisions", rvprop="ids|timestamp|content", rvslots="main")["query"]
            to = {m["from"]: m["to"] for k in ("normalized", "redirects") for m in d.get(k, [])}
            by, late = {p["title"]: p for p in d["pages"]}, []
            for t in todo:
                k = t
                while k in to and to[k] != k: k = to[k]
                p = by.get(k)
                if not p or p.get("missing"): print("missing ", t); continue
                if "revisions" not in p: late.append(t); continue      # the answer was full: ask again for the rest
                rev = p["revisions"][0]
                rec = {"title": p["title"], "asked": t, "revid": rev["revid"], "timestamp": rev["timestamp"],
                       "url": f"https://en.wikipedia.org/w/index.php?oldid={rev['revid']}", "text": rev["slots"]["main"]["content"]}
                path(t).write_text(json.dumps(rec, ensure_ascii=False, indent=0), encoding="utf-8")
                print("saved   ", t, "->", p["title"], rev["timestamp"], len(rec["text"]), flush=True)
            if len(late) == len(todo): print("no text ", late); break
            todo = late
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); main()
