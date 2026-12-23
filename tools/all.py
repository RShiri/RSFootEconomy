"""Everything, in order, for every league that has its data.   py tools/all.py [league ...]      logs: private/work/<league>_<tool>.txt
Reading and history per league in parallel, then across.py for all of them, then values, future shares, photos and the build in parallel."""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from league import LEAGUES, ROOT
def run(k, *tools):
    for t in tools:
        t, *a = t.split(); f = ROOT / f"private/work/{k}_{t}.txt"; f.parent.mkdir(parents=True, exist_ok=True)
        with open(f, "w", encoding="utf-8") as h: r = subprocess.run([sys.executable, str(ROOT / f"tools/{t}.py"), *a], stdout=h, stderr=subprocess.STDOUT, env={**os.environ, "FM_LEAGUE": k, "PYTHONIOENCODING": "utf-8"}, cwd=ROOT)
        if r.returncode: return f"{k} {t} FAILED\n" + f.read_text(encoding="utf-8")[-900:]
    return f"{k}: " + [x for x in f.read_text(encoding="utf-8").splitlines() if x.strip()][-1][:200]
def main():
    sys.stdout.reconfigure(encoding="utf-8"); L = sys.argv[1:] or [k for k in LEAGUES if any((ROOT / f"data/src/{k}/finance{s}.json").exists() for s in ("", "_a")) and any((ROOT / f"data/src/{k}/clauses{s}.json").exists() for s in ("", "_a"))]
    with ThreadPoolExecutor(5) as p:
        print(*p.map(lambda k: run(k, "parse_transfers", "history"), L), sep="\n"); print(run(L[0], "across", "tm_fill"))
        print(*p.map(lambda k: run(k, *(["add_sellon"] if (ROOT / f"sources/{k}/sellon_extra.json").exists() else []), "value_model"), L), sep="\n")
        print(*p.map(lambda k: run(k, "future_sales", "photos --missing", "build"), L), sep="\n"); print(run(L[0], "build_home", "build_assets", "stamp"))
if __name__ == "__main__": main()
