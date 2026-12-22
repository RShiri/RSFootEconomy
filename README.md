# RSFootEconomy

Football money, club by club: income and costs, transfers, release clauses, contracts and our own player values.
First stage: La Liga, season 2026-27. English and Hebrew.

**Site: https://rshiri.github.io/RSFootEconomy/**

- Every figure carries its source and date, and a mark: official, press report, market value, our estimate or our sum. What we could not find stays "unknown".
- A non-commercial demo of presenting data. Not affiliated with LaLiga or any club.
- Performance data: [RSoccer](https://rshiri.github.io/RSoccer/). Transfers and contract dates partly from Wikipedia (CC BY-SA 4.0). Some accounts are read through PSRwatch. Market values and photos: FotMob.

`data/src/` holds the data, `py tools/build.py` checks it and writes `site/data/laliga.js`, and `site/` is the whole site (no build step). Data shapes: `docs/CONTRACT.md`. Plan (Hebrew): `PLAN.html`.
