"""Read the football data of the 20 La Liga clubs from the sibling folder ../RSoccer (READ ONLY) and write data/src/rsoccer.json
plus the crests in site/assets/crests/.   py tools/from_rsoccer.py"""
import glob, json, re, shutil, sys
from datetime import datetime, timezone
from pathlib import Path
from build import CLUBS, ROOT, fold
RS = ROOT.parent / "RSoccer"
SEASON = "2026-27"
NAMES = {"Deportivo Alavés": "alaves", "Athletic Club": "athletic", "Atletico Madrid": "atletico", "Barcelona": "barcelona", "Real Betis": "betis",
         "Celta Vigo": "celta", "Deportivo A Coruña": "deportivo", "Elche": "elche", "Espanyol": "espanyol", "Getafe": "getafe", "Levante": "levante",
         "Málaga": "malaga", "Osasuna": "osasuna", "Racing Santander": "racing", "Rayo Vallecano": "rayo", "Real Madrid": "real-madrid",
         "Real Sociedad": "real-sociedad", "Sevilla": "sevilla", "Valencia": "valencia", "Villarreal": "villarreal"}
EN = {"Atletico Madrid": "Atlético Madrid", "Deportivo A Coruña": "Deportivo La Coruña"}
PHOTO = "https://images.fotmob.com/image_resources/playerimages/%s.png"
# FotMob spelling -> WhoScored spelling, for names the matching below cannot settle (checked by hand)
ALIAS = {"Adria Altimira": "Adria Alti"}
LOOSE = {}   # names settled by the word rule, printed for a check by eye

def js_value(path, marker):
    t = (RS / path).read_text(encoding="utf-8")
    return json.JSONDecoder().raw_decode(t[t.index(marker) + len(marker):].lstrip())[0]

def matcher(players):
    """name -> player among `players`: same folded name, else the only one whose words contain (or are contained in) the name's words."""
    exact = {}
    for p in players: exact.setdefault(fold(p["name"]), []).append(p)
    def find(name):
        n = fold(ALIAS.get(name, name)); hit = exact.get(n, [])
        if not hit:
            w = set(n.split())
            hit = [p for p in players if (lambda q: q <= w or w <= q)(set(fold(p["name"]).split()))]
            if len(hit) == 1: LOOSE[name] = hit[0]["name"]
        return hit[0] if len(hit) == 1 else None
    return find

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    X = js_value(f"cross/{SEASON}.js", f'RS_X["{SEASON}"]=')
    IX = js_value("cross_index.js", "window.RS_XI=")
    F, K = {n: i for i, n in enumerate(IX["fields"])}, {n: i for i, n in enumerate(IX["clubKeys"])}
    ci = next(i for i, c in enumerate(X["comps"]) if c["k"] == "laliga")
    he = json.loads((RS / "leagues/teams_he.json").read_text(encoding="utf-8"))
    out = ROOT / "site/assets/crests"; out.mkdir(parents=True, exist_ok=True)
    clubs, players = [], []
    for c in X["clubs"]:
        if c[0] != ci: continue
        i, h, m = NAMES[c[1]], he.get(c[1]), c[11]
        shutil.copyfile(RS / "team_logos/laliga" / (c[1] + ".png"), out / (i + ".png"))
        r = dict(zip("rank P W D L GF GA Pts".split(), c[3:11]))
        clubs.append({"id": i, "rs": c[1], "name": {"en": EN.get(c[1], c[1]), "he": h[0] if isinstance(h, list) else h}, "crest": f"assets/crests/{i}.png", **r,
                      "xg": round(m[K["xg"]] * r["P"], 1), "xga": round(m[K["xga"]] * r["P"], 1),
                      "xg_pg": m[K["xg"]], "xga_pg": m[K["xga"]]})
    clubs.sort(key=lambda c: c["rank"])
    for p in X["players"]:
        if p[0] != ci: continue
        g = lambda k: p[F[k]]
        ph = g("ph") if isinstance(g("ph"), int) and g("ph") else None
        pv = None if g("pvm") is None else round(g("pvm") + (g("pvd") or 0), 3)
        players.append({"pid": str(ph) if ph else "n:" + fold(g("n")), "name": g("n"), "club": NAMES[g("t")], "pos": g("ppos") or g("pos"), "mp": g("mp"), "st": g("st"),
                        "min": g("min"), "g": g("g"), "a": g("a"), "xg": g("xg"), "xa": g("xa"), "rat": g("rat"), "pv": pv,
                        "photo": PHOTO % ph if ph else None, "mv": None})
    # market values: every match file, oldest first, so the latest one wins
    D = js_value(f"laliga/data/{SEASON}.js", f'LL_DATA.seasons["{SEASON}"]=')
    day = {str(m["id"]): m for m in D["matches"]}
    sources, un, dates = {}, {}, []
    for f in sorted(glob.glob(str(RS / "pv/live/laliga/*.js")), key=lambda f: day.get(Path(f).stem, {}).get("date", "")):
        mid = Path(f).stem; m = day.get(mid)
        if not m: continue
        t = Path(f).read_text(encoding="utf-8"); mv = json.JSONDecoder().raw_decode(t[t.index(f'LL_LIVE["{mid}"]=') + len(f'LL_LIVE["{mid}"]='):])[0].get("mv") or {}
        find = matcher([p for p in players if p["club"] in (NAMES[m["home"]], NAMES[m["away"]])])
        for n, v in mv.items():
            p = find(n)
            if not p: un[(n, m["home"], m["away"])] = v; continue
            if not v: continue
            s = "r-" + mid
            sources[s] = {"title": f"FotMob match page: {m['home']} v {m['away']} (market values, read by RSoccer)", "publisher": "FotMob", "date": m["date"], "kind": "market",
                          "url": f"https://www.fotmob.com/match/{mid}"}
            p["mv"] = {"v": round(v / 1e6, 2), "lo": None, "hi": None, "kind": "market", "date": m["date"], "src": [s]}
    # a player who changed La Liga clubs during the season has a row at each: keep the club he played for last, the other goes to `prev`
    by = {}
    for p in players: by.setdefault(p["pid"], []).append(p)
    last = lambda p: (p["mv"] or {}).get("date") or ""
    for rows in by.values():
        if len(rows) > 1:
            rows.sort(key=last, reverse=True)
            print("two clubs, kept", rows[0]["club"] + ":", rows[0]["name"], [r["club"] for r in rows[1:]])
            rows[0]["prev"] = [{k: r[k] for k in ("club", "mp", "st", "min", "g", "a", "xg", "xa")} for r in rows[1:]]
            for r in rows[1:]: players.remove(r)
    used = {s for p in players if p["mv"] for s in p["mv"]["src"]}
    sources = {k: v for k, v in sources.items() if k in used}
    gen = max(m["date"] for m in D["matches"] if m.get("played"))
    d = {"season": SEASON, "generated": gen, "read": datetime.now(timezone.utc).date().isoformat(),
         "fields": {"xg/xga (clubs)": "season totals = RSoccer's per-game value x matches played", "xg_pg/xga_pg": "per game",
                    "pv": "possession value per 90: on-ball moves + defending (RSoccer pvm + pvd)", "generated": "date of the latest match played in the data"},
         "sources": sources, "clubs": clubs, "players": players}
    dst = ROOT / "data/src/rsoccer.json"; dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(clubs), "clubs,", len(players), "players; market value:", sum(1 for p in players if p["mv"]))
    for c in CLUBS:
        q = [p for p in players if p["club"] == c]; no = [f"{p['name']} {p['min']}'" for p in q if not p["mv"]]
        print(f"  {c:14} {len(q) - len(no)}/{len(q)}", "missing: " + ", ".join(no) if no else "")
    print("matched by the word rule:", LOOSE)
    print("values with no player:", {k: v for k, v in un.items()})
if __name__ == "__main__": main()
