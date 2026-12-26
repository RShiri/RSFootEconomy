# RSFootEconomy

Football money, club by club: income and costs, transfers, release clauses, contracts and our own player values.
Five leagues (La Liga, Premier League, Serie A, Bundesliga, Ligue 1), 96 clubs, season 2026-27, in English and Hebrew.

**Live site: https://rshiri.github.io/RSFootEconomy/**

[![Share picture of the site](site/assets/og.png)](https://rshiri.github.io/RSFootEconomy/)

## What to look at first

- **[Who sold well](https://rshiri.github.io/RSFootEconomy/)**: fees received against fees spent for every club, with a league filter. Many fees are never published, so each answer is tested: would it still hold if every missing fee was a high one?
- **What we could find**: how much of the picture we have, by league and by who gave the number.
- **A club page**, for example [Real Betis](https://rshiri.github.io/RSFootEconomy/?league=laliga#/club/betis): income, squad, contracts, clauses and rights in players already sold.

## The data

| Fees this season | |
|---|---|
| Deals that can have a fee | 1,671 |
| Fee found | 972 (58%) |
| from an official statement, some of them quoted by the press | 15 |
| from a press report | 725 |
| from Transfermarkt, marked as its own estimate | 232 |
| Fee not found | 699, of which 541 are loans |

Every figure carries its source, its date and a mark: official, press report, market value, our estimate or our sum. What we could not find stays "unknown" and is never filled in.

```mermaid
flowchart LR
  A[RSoccer results<br>and player stats] --> D
  B[Wikipedia and Wikidata<br>transfers, contracts] --> D
  C[Club accounts, press reports,<br>Transfermarkt pages saved by hand] --> D
  D[data/src/league/*.json<br>one record per figure, with source] --> E[across.py<br>one fee for a deal between two leagues]
  E --> F[value_model.py<br>our price for a player, with a range]
  F --> G[build.py<br>checks, then site/data/league.js]
  G --> H[build_home.py<br>all leagues: site/data/all.js]
  H --> I[site/<br>plain HTML, CSS and JavaScript]
```

## Checks

`python tests/test_data.py` needs only the Python standard library and runs on every push to `main` and every pull request. It

- counts every total on the opening page again from the five league files,
- checks that every fee and every line of club accounts names a source that exists, and that low ≤ value ≤ high,
- checks that a deal between two leagues has the same fee in both,
- checks that the English and Hebrew texts match, and that the numbers in the table above are still true.

`tests/test_home.py` opens the pages in a real Chrome (it needs `playwright`) and compares every sum with the league pages, at four screen widths and in both languages. It runs by hand.

## Run it

Open `site/index.html`. There is no server and no build step for the page.

```
python tools/all.py          # rebuild every league, then the opening page (see below)
python tools/build_home.py   # the opening page's data only, offline
python tools/stamp.py        # after any change under site/
```

A full rebuild needs numpy, pandas and scikit-learn, plus files that are not in this repo: RSoccer's data and the public dataset the value model learns from. The built data is committed, so the site and its checks work without them.

Each league has `leagues/<key>.json`, `data/src/<key>/` and `sources/<key>/`. A tool takes its league from the environment variable `FM_LEAGUE` (default `laliga`).
Data shapes: [docs/CONTRACT.md](docs/CONTRACT.md). Design: [docs/DESIGN.md](docs/DESIGN.md). Plan, in Hebrew: `PLAN.html`.

## Limits

- 42% of the fees are missing, so club totals are what we found, not what was paid. Most missing ones are loan fees.
- Most fees are press reports. Clubs rarely publish them.
- Received fees are gross: a share owed to a former club is not taken off.
- Our player values are a model's estimate with a wide range, not a price.
- Clubs group income in different ways. A figure on another basis is marked next to it.

## Credits

A non-commercial demo of presenting data, not affiliated with any league or club. Performance data: [RSoccer](https://rshiri.github.io/RSoccer/). Transfers and contract dates partly from Wikipedia (CC BY-SA 4.0). Some accounts are read through PSRwatch. Fees no other source gave: Transfermarkt. Market values and photos: FotMob; other photos: Wikimedia Commons, credited on the Sources page.

Built by Ram Shiri. More projects: https://rshiri.github.io/
