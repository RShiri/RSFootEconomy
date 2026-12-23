"""LaLiga's squad cost limits, 2019-20 to 2025-26, typed from the official tables the user saved by hand (images; private/laliga).
Every first-division column is checked against the total printed on the table. Writes data/src/limits.json."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
ID = {"ath":"athletic","bar":"barcelona","rma":"real-madrid","atm":"atletico","sev":"sevilla","bet":"betis","rso":"real-sociedad","val":"valencia","osa":"osasuna","ala":"alaves",
      "vil":"villarreal","cel":"celta","ray":"rayo","get":"getafe","esp":"espanyol","lev":"levante","elc":"elche","dep":"deportivo","rac":"racing","mal":"malaga"}
# season: (date of the table, columns, printed totals, first division, our clubs in the second division); EUR thousands
S = {
"2025-26": ("2026-03-03", 2, (2704684, 2779732), "sev 22139 22139 ath 126050 132050 bar 351284 432807 esp 56587 57088 rma 761226 761226 atm 326989 336268 bet 125946 122147 lev 35537 17446 rso 128259 128259 mll 60917 60966 val 91238 95667 osa 54530 57262 ala 40999 47788 elc 40480 36868 vil 173084 173084 cel 91124 91124 ray 47028 48952 ovi 45120 46815 gir 75442 76959 get 50705 34818",
  "dep 11490 13253 rac 12106 13850 mal 11718 11718"),
"2024-25": ("2025-02-18", 2, (2608092, 2671897), "ath 100818 105818 bar 426427 463642 esp 8789 7812 rma 754894 754894 atm 310745 314281 sev 2499 684 bet 108990 108387 rso 159259 160173 mll 58841 58841 val 74608 79998 osa 51862 52839 ala 38628 46138 vil 135860 135860 cel 77570 77570 ray 45371 45371 vld 41836 47037 leg 37138 34661 gir 94464 98877 lpa 40320 39842 get 39172 39172",
  "dep 13451 14678 lev 4266 4266 rac 12257 13773 elc 14992 16016 mal 9816 11840"),
"2023-24": ("2024", 2, (2563881, 2539492), "ath 100062 100062 bar 270026 204161 rma 727451 727451 atm 296357 303408 sev 168720 152286 bet 89906 93241 rso 124749 144941 cad 49276 49486 mll 60951 60963 val 85528 85528 osa 47133 52996 ala 31278 31288 vil 143918 143918 cel 79887 81187 ray 51535 51535 gir 51976 52171 gra 47585 62660 lpa 35188 33721 get 40275 41633 alm 62081 66857",
  "esp 10071 9447 lev 4753 4753 rac 7358 7883 elc 23946 23854"),
"2022-23": ("2023-02-20", 2, (3052069, 3022636), "ath 127120 127120 bar 656429 648824 esp 72737 69970 rma 683462 683462 atm 341040 315826 sev 199855 191356 bet 96725 100643 rso 134199 134199 cad 45977 46979 mll 49692 50203 val 75835 79991 osa 52134 52134 elc 42672 42672 vil 151206 151206 cel 63855 64379 ray 49903 50398 vld 46686 48683 gir 42724 43477 get 69070 68800 alm 50749 52315",
  "lev 11948 11699 rac 8505 9973 ala 9811 9986 mal 11500 11793"),
"2021-22": ("2022", 2, (2277214, 2046983), "ath 111818 124654 bar 97942 -144353 esp 77873 79418 rma 739163 739163 atm 171606 161221 sev 200399 199147 bet 70864 61254 rso 127704 111230 lev 32108 33828 cad 45388 47602 mll 46129 48210 val 30986 57748 osa 56230 56430 ala 42858 42341 elc 41525 44731 vil 159292 148342 cel 65530 66447 ray 41829 48088 gra 53498 56793 get 64470 64688",
  "mal 12789 12688"),
"2020-21": ("2021", 3, (2333027, 2224105, 2231120), "ath 119819 110735 110735 bar 382717 347078 347078 rma 468529 473343 473343 atm 252720 217315 217315 sev 185809 183319 183319 bet 71304 66253 66253 rso 100876 95200 95200 lev 37613 36558 36558 cad 41028 39930 43168 val 103390 93133 93133 osa 46638 45732 46748 ala 42028 39403 41678 elc 34600 32250 32250 vil 145242 142986 142986 cel 62518 65110 65110 vld 49361 47204 47204 gra 56483 56813 56813 eib 42706 42017 42017 hue 37057 37366 37852 get 52589 52361 52361",
  "esp 45342 44762 47092 ray 16412 15756 15756 mal 3671 2964 2964"),
"2019-20": ("2020", 3, (2936949, 2979603, 2986557), "ath 103183 103183 103183 bar 671429 656429 656429 esp 68738 86338 86338 rma 641049 641049 641049 atm 348500 348500 348500 sev 185166 185166 185166 bet 100346 102426 102426 rso 81135 85572 85572 lev 54604 54604 54604 mll 29968 33533 33533 val 170673 177107 177107 osa 38693 38846 40450 ala 49771 49371 53171 vil 108587 113387 113387 cel 62123 68323 69873 leg 52082 52082 52082 vld 32034 34867 34867 gra 35461 37898 37898 eib 47123 47123 47123 get 56284 63799 63799",
  "dep 11354 13414 13414 rac 5078 5827 5827 elc 5084 5624 5624 ray 19061 21061 21061 mal 9905 9905 9905"),
}
def rows(t, n):
    w = t.split(); return {w[i]: [int(x) for x in w[i + 1:i + 1 + n]] for i in range(0, len(w), n + 1)}
def main():
    sys.stdout.reconfigure(encoding="utf-8"); clubs, league, src = {}, {}, {}
    for s, (d, n, tot, one, two) in S.items():
        A = rows(one, n); assert len(A) == 20, (s, len(A))
        for i in range(n):
            x = sum(v[i] for v in A.values()); print(s, ("summer", "winter", "final")[i], x, "printed", tot[i], "OK" if x == tot[i] else f"DIFFERENCE {x - tot[i]}")
        sid = "l-" + s; src[sid] = {"title": f"Squad cost limits, season {s}", "publisher": "LALIGA", "url": "https://www.laliga.com/en-NG/transparency/economic-management/squad-cost-limit", "date": d, "kind": "official"}
        F = lambda v: {"v": v / 1000, "kind": "official", "date": d, "src": [sid]}
        for div, T in ((1, A), (2, rows(two, n))):
            for k, v in T.items():
                if k in ID: clubs.setdefault(ID[k], {})[s] = {"div": div, **{c: F(v[i]) for i, c in enumerate(("summer", "winter", "final")[:n])}}
        league[s] = {c: F(tot[i]) for i, c in enumerate(("summer", "winter", "final")[:n])}
    assert len(clubs) == 20; print({k: len(v) for k, v in clubs.items()})
    (ROOT / "data/src/laliga/limits.json").write_text(json.dumps({"sources": src, "clubs": clubs, "league": league}, ensure_ascii=False, indent=0), encoding="utf-8")
if __name__ == "__main__": main()
