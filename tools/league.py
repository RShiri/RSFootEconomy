"""Which league the tools work on: the environment variable FM_LEAGUE (default laliga); its clubs and names are in leagues/<key>.json.
Data: data/src/<key>/, hand-read figures: sources/<key>/, Wikipedia pages (shared by all leagues): sources/wikipedia/."""
import json, os, re, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
KEY = os.environ.get("FM_LEAGUE") or "laliga"
LEAGUES = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "leagues").glob("*.json"))}
if KEY not in LEAGUES: raise SystemExit(f"no leagues/{KEY}.json")
L = LEAGUES[KEY]
CLUBS = [c["id"] for c in L["clubs"]]
SRC, HAND, WP = ROOT / "data" / "src" / KEY, ROOT / "sources" / KEY, ROOT / "sources" / "wikipedia"
HOME = {c["id"]: k for k, l in LEAGUES.items() for c in l["clubs"]}          # club id -> its league
if len(HOME) != sum(len(l["clubs"]) for l in LEAGUES.values()): raise SystemExit("a club id is used in two leagues")

def fold(s):
    s = s.replace("ø", "o").replace("Ø", "O").replace("ł", "l").replace("ı", "i").replace("đ", "d").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip()
