# RSFootEconomy

Football money, club by club: income and costs, transfers, release clauses, contracts and our own player values.
Five leagues (La Liga, Premier League, Serie A, Bundesliga, Ligue 1), 96 clubs, season 2026-27. English and Hebrew.

**Site: https://rshiri.github.io/RSFootEconomy/**

- Every figure carries its source and date, and a mark: official, press report, market value, our estimate or our sum. What we could not find stays "unknown".
- A non-commercial demo of presenting data. Not affiliated with any league or club.
- Performance data: [RSoccer](https://rshiri.github.io/RSoccer/). Transfers and contract dates partly from Wikipedia (CC BY-SA 4.0). Some accounts are read through PSRwatch. Fees no other source gave: Transfermarkt, marked as its own estimate. Market values and photos: FotMob; other photos: Wikimedia Commons, credited on the Sources page.

Leagues: La Liga, Premier League (`?league=epl`), Serie A (`seriea`), Bundesliga (`bundesliga`), Ligue 1 (`ligue1`). `py tools/all.py` rebuilds them all. Each league has `leagues/<key>.json`, `data/src/<key>/` and `sources/<key>/`; the tools take the league from the environment variable `FM_LEAGUE` (default `laliga`). `py tools/build.py` checks the data and writes `site/data/<key>.js`, and `site/` is the whole site (no build step). Data shapes: `docs/CONTRACT.md`. Plan (Hebrew): `PLAN.html`.
