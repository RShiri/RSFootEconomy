"""The published data against itself, with no browser: python -m pytest tests/test_data.py   (or: python tests/test_data.py)
Every total on the opening page is counted again from the five league files, every fee must name a source, and the two languages must hold the same texts."""
import json, pathlib, re, shutil, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; SITE = ROOT / "site"
sys.path.insert(0, str(ROOT / "tools"))
from build_home import FEE, read, season

KEYS = ["laliga", "epl", "seriea", "bundesliga", "ligue1"]
LG = {k: read(k) for k in KEYS}; ALL = read("all"); S = ALL["meta"]["season"]
CLUB = {c["id"]: k for k, d in LG.items() for c in d["clubs"]}
val = lambda t: (t.get("fee") or {}).get("v")
can_have_fee = lambda t: t["type"] in FEE or (val(t) or 0) > 0
near = lambda a, b: abs((a or 0) - (b or 0)) < .01

def deals():
    """Every deal of the season once, written apart from build_home.py: a deal between two leagues is dropped from the seller's file."""
    out = []
    for k, d in LG.items():
        for t in d["transfers"]:
            if season(t["window"]) != S or not can_have_fee(t): continue
            to = t["to"].get("id") or t["to"].get("xid")
            if not t["to"].get("id") and to in CLUB: continue
            out.append(t)
    return out

def figures(x, path=""):
    """Every object that is a figure: a value with a kind."""
    if isinstance(x, dict):
        if "v" in x and "kind" in x: yield path, x
        for k, y in x.items():
            if k != "sources": yield from figures(y, f"{path}/{k}")
    elif isinstance(x, list):
        for i, y in enumerate(x): yield from figures(y, f"{path}/{i}")

def test_clubs():
    assert len(CLUB) == 96 == sum(len(d["clubs"]) for d in LG.values()) == len(ALL["clubs"])
    assert [len(LG[k]["clubs"]) for k in KEYS] == [20, 20, 20, 18, 18]
    for d in LG.values():
        for c in d["clubs"]:
            assert c["name"]["en"] and c["name"]["he"], c["id"]
            assert (SITE / c["crest"]).is_file(), c["crest"]
            assert c["W"] + c["D"] + c["L"] == c["P"] and 3 * c["W"] + c["D"] - c["Pts"] >= 0, c["id"]      # points can be taken off, never added

def test_deals_are_well_formed():
    for k, d in LG.items():
        ids = [t["id"] for t in d["transfers"]]; assert len(ids) == len(set(ids)), k + ": a deal id twice"
        own = {c["id"] for c in d["clubs"]}
        for t in d["transfers"]:
            ends = [t["from"].get("id"), t["to"].get("id")]
            assert any(e in own for e in ends) and all(e is None or e in own for e in ends), f"{k} {t['id']}: clubs"
            assert re.fullmatch(r"\d{4}(-\d\d)?[ -]?(summer|winter)|\d{4}-(summer|winter)", t["window"]), f"{k} {t['id']}: window {t['window']}"

def test_every_figure_has_a_source_and_a_sound_range():
    n = 0
    for k, d in LG.items():
        for p, f in figures(d):
            if f["v"] is None: continue
            n += 1; lo, hi = f.get("lo"), f.get("hi")
            assert f["kind"] in ("official", "press", "market", "tm", "estimate", "calc"), f"{k}{p}: kind {f['kind']}"
            assert (lo is None or lo <= f["v"] + .01) and (hi is None or hi >= f["v"] - .01), f"{k}{p}: {lo} {f['v']} {hi}"
            if "/fee" in p or "/finance/" in p: assert f.get("src"), f"{k}{p}: no source"
            for s in f.get("src") or []: assert s in d["sources"], f"{k}{p}: unknown source {s}"
    assert n > 5000

def test_sources():
    for k, d in LG.items():
        for i, s in d["sources"].items():
            assert s.get("title"), f"{k} {i}: no title"
            if s.get("url"): assert re.match(r"https?://[^\s\"<>]+$", s["url"]), f"{k} {i}: {s['url']}"

def test_a_deal_between_two_leagues_has_one_fee():
    seen, n = {}, 0
    for k, d in LG.items():
        for t in d["transfers"]:
            a, b = (t[e].get("id") or t[e].get("xid") for e in ("from", "to"))
            if season(t["window"]) != S or CLUB.get(a) == CLUB.get(b) or a not in CLUB or b not in CLUB: continue
            x = (t["player"], a, b, t["type"])
            if x in seen: n += 1; assert seen[x] == val(t), x
            seen[x] = val(t)
    assert n > 50

def test_opening_page_totals():
    T = deals(); known = [t for t in T if val(t) is not None]; o = ALL["all"]["once"]
    assert (o["total"], o["known"]) == (len(T), len(known)); assert near(o["v"], sum(val(t) for t in known))
    flow = ALL["all"]["flow"]; cells = [c for r in flow.values() for c in r.values()]
    assert sum(c["total"] for c in cells) == len(T) and near(sum(c["v"] or 0 for c in cells), o["v"])
    for l in ALL["all"]["leagues"]:
        T = [t for t in LG[l["key"]]["transfers"] if season(t["window"]) == S and can_have_fee(t)]
        for side, end in (("o", "to"), ("i", "from")):
            mine = [t for t in T if t[end].get("id")]
            assert l[side]["total"] == len(mine) and near(l[side]["v"], sum(val(t) or 0 for t in mine)), (l["key"], side)
            clubs = [c[side] for c in ALL["clubs"] if c["lg"] == l["key"]]
            assert sum(c["total"] for c in clubs) == len(mine), (l["key"], side)

def test_coverage_panel():
    T = deals(); s = ALL["all"]["seen"]; kinds = {}
    for t in T:
        if val(t) is not None: kinds[t["fee"]["kind"]] = kinds.get(t["fee"]["kind"], 0) + 1
    assert s["kinds"] == kinds and s["total"] == len(T)
    for g, L in (("loan", [t for t in T if t["type"] == "loan"]), ("move", [t for t in T if t["type"] != "loan"])):
        assert s[g] == [sum(val(t) is not None for t in L), len(L)], g
    for l in ALL["all"]["leagues"]:
        x = l["seen"]; assert x["loan"][0] + x["move"][0] == sum(x["kinds"].values()) and x["loan"][1] + x["move"][1] == x["total"], l["key"]

def test_what_a_high_fee_means():
    """The page says about nine in ten of the paid fees we found are lower than the one it calls high."""
    for g in ("loan", "move"):
        paid = [val(t) for t in deals() if (val(t) or 0) > 0 and (t["type"] == "loan") == (g == "loan")]; u = ALL["all"]["usual"][g]
        assert u["n"] == len(paid); assert .85 <= sum(v < u["p90"] for v in paid) / len(paid) <= .91, g
        assert .4 <= sum(v < u["p50"] for v in paid) / len(paid) <= .5, g

def test_builder_output_is_committed():
    """site/data/all.js is what tools/build_home.py makes from the league files."""
    import build_home
    f = SITE / "data/all.js"; before = f.read_bytes()
    try: build_home.main(); after = f.read_bytes()
    finally: f.write_bytes(before)
    assert before.replace(b"\r\n", b"\n") == after.replace(b"\r\n", b"\n"), "run tools/build_home.py and tools/stamp.py"

def test_addresses_are_stamped():
    import stamp
    f = SITE / "index.html"; before = f.read_bytes()
    try: stamp.main(); after = f.read_bytes()
    finally: f.write_bytes(before)
    assert before.replace(b"\r\n", b"\n") == after, "run tools/stamp.py"
    for p in re.findall(r'(?:src|href)="((?:js|css|data|assets)/[\w./-]+)[?"]', before.decode("utf-8")): assert (SITE / p).is_file(), p

def test_two_languages():
    node = shutil.which("node")
    if not node: return
    js = "global.window={};require(process.argv[1]);process.stdout.write(JSON.stringify(window.FM_T))"
    T = json.loads(subprocess.run([node, "-e", js, str(SITE / "js/i18n.js")], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    assert set(T["en"]) == set(T["he"]), sorted(set(T["en"]) ^ set(T["he"]))
    holes = lambda s: set(re.findall(r"\{(\w+)\}", s if isinstance(s, str) else json.dumps(s)))
    names = {"lg", "lgn", "lgn_only"}                                                      # the league's name has a form for each language
    for k in T["en"]: assert holes(T["en"][k]) - names == holes(T["he"][k]) - names, k
    code = "".join((SITE / "js" / f).read_text(encoding="utf-8") for f in ("app.js", "core.js", "home.js", "pages.js", "club.js", "charts.js"))
    for k in set(re.findall(r'\bth?\("(\w+)"[,)]', code)): assert k in T["en"], "no text for " + k

def test_readme_numbers():
    r = (ROOT / "README.md").read_text(encoding="utf-8"); o = ALL["all"]["once"]; k = o["kinds"]
    for n in (o["known"], o["total"], k["official"], k["press"], k["tm"]): assert f"{n:,}" in r, f"README: {n:,}"

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); bad = 0
    for n, f in list(globals().items()):
        if n.startswith("test_") and callable(f):
            try: f(); print("ok  ", n)
            except AssertionError as e: bad += 1; print("FAIL", n, e)
    sys.exit(bad > 0)
