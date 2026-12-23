"""FotMob ids kept in the raw match files of RSoccer's source repos (read only) -> private/fotmob_ids.json {id: {names, clubs}}.   py tools/raw_ids.py"""
import collections, concurrent.futures as cf, glob, json, re, sys
from league import ROOT
def one(f):
    t = open(f, encoding="utf-8", errors="ignore").read(); i = t.find('"_fotmob_player_ids"')
    if i < 0: return []
    try: l = json.JSONDecoder().raw_decode(t[t.index("[", i):])[0]
    except ValueError: return []
    H = {a: json.loads(f'"{n}"') for a, n in re.findall(r'"(home|away)":\s*\{"teamId":\s*\d+,\s*"name":\s*"((?:[^"\\]|\\.)*)"', t)}
    return [(x["fotmob_id"], x["player"], H.get(x["team"])) for x in l if x.get("fotmob_id")]
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = [f for r in ("XLALIGA/laliga", "XEPL/epl", "XUCL/ucl", "XSERIEA/seriea", "XBUNDESLIGA/bundesliga", "XLIGUE1/ligue1") for f in glob.glob(str(ROOT.parent / r / "matches/*/*.json"))]
    N, C, bad, noclub = collections.defaultdict(set), collections.defaultdict(set), 0, 0
    with cf.ProcessPoolExecutor(6) as p:
        for l in p.map(one, R, chunksize=40):
            bad += not l
            for i, n, c in l:
                N[i].add(n)
                if c: C[i].add(c)
                else: noclub += 1
    (ROOT / "private/fotmob_ids.json").write_text(json.dumps({str(i): {"names": sorted(N[i]), "clubs": sorted(C[i])} for i in N}, ensure_ascii=False), encoding="utf-8")
    print(len(R), "files,", bad, "without a list;", len(N), "players; rows without a club", noclub)
if __name__ == "__main__": main()
