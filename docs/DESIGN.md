# RSFootEconomy design

A relative of RSoccer's "Daylight": white page, Barlow Condensed italic capitals, Heebo in Hebrew, one lime, cut corners, player photos.
Its own character comes from things that prove money is real: the page head is a banknote field with security-print lines
(`site/assets/guilloche.svg`), every figure carries a stamp, like the marks on precious metal, and the source opens as a dark slip.
The user has not chosen a final design; everything a new one would replace is in one file.

## Files
| File | Holds |
|---|---|
| `site/css/tokens.css` | every colour, font, size, space, corner shape and the head picture. **Swap this file to change the design.** |
| `site/css/site.css` | layout and components; uses tokens only |
| `site/js/i18n.js` | all text, English and Hebrew, same keys and same `{values}` in both |
| `site/js/config.js` | `SHOW_FOTMOB`: true shows FotMob values and photos; false hides both, everywhere |
| `site/js/core.js` | language, escaping, numbers, the figure and its slip, sums, sortable table |
| `site/js/charts.js` | bars, two-sided bars, scatter, player value bar, income split |
| `site/js/pages.js` | one function per page (`X.PG`) |
| `site/js/app.js` | hash router, filters, language switch |

No build step, no fetch, no modules: `site/index.html` also works from a double click. `window.FM` (site/data/laliga.js) is the only data read.

## The opening page
No `?league=` opens all leagues together (`site/js/home.js`, data `site/data/all.js` from `tools/build_home.py`, always built after the leagues). La Liga is `?league=laliga`; an old address such as `#/club/betis` still means La Liga.
A deal between two leagues is taken once, from the buyer's file. `py tests/test_home.py` compares every sum with the league pages. In the money table only the likely number is written (`num`), the range is in the slip.

## Who sold well, and what we could find
Both are on the opening page only (`sold`, `seen` in `site/js/home.js`) and read `all.seen` and `all.usual` from `all.js`.
Who sold well sets fees received against fees spent, with a league filter kept in the address (`#/home?lg=epl`). Missing fees are never filled in. The balance is tested instead: every missing fee on the side that could turn the answer is taken as a high one of its kind (`usual.p90`: about nine in ten paid fees are lower), and then as a middle one (`p50`).
"Complete" = nothing is missing on that side, "Holds" = the sign stays with high fees, "Likely" = it stays with middle ones, "Open" = it does not. The test starts from the low end of the balance, and always works against the answer. It says nothing about how right the fees we did find are.
Its scatter uses square root axes (`xlog: "root"`), so zero has a place and the small clubs do not pile up.
What we could find is one bar per league, by who gave the fee, with the missing transfers and missing loans apart. A deal between two leagues is in both leagues' bars and once in the total.

## Rights in players already sold
`site/data/assets.js` (`tools/build_assets.py`) feeds one table near the top of the opening page and of every league page: shares of the next sale and buy-back rights, both from `future_sales.py`. A buy-back is worth our value minus the agreed price, never below zero.
The two columns are not added together, because a club can use only one of them. After any change under `site/` run `py tools/stamp.py`: it versions the scripts, or browsers show the old ones for ten minutes.

## Swapping the design
1. Copy `tokens.css`, change the values, link the copy in `index.html`. Keep the names.
2. `--signal` must carry `--signal-ink` text at 4.5:1; `--deep` is the signal's readable form on white.
3. `--in`, `--out` and `--s-*` are chart colours: check them again (see Charts).
4. `--print: none` removes the head lines. `--cut: none; --cut-s: none` squares the corners.
5. The Google Fonts link is in `index.html`. Offline the site falls back to system fonts.
6. The shapes of the marks are in `core.js` (`MK`), because shape, not colour, carries the meaning. Marks 1 and 2 below must stay distinct in grey.

## The figure (`X.fig`)
| Kind | Shape | Meaning |
|---|---|---|
| official | filled octagon with a tick | club, league, regulator or audited accounts |
| press | outlined page with lines | reported, not confirmed |
| market | diamond with a dot | a third party's valuation |
| estimate | dashed circle with a wave | ours, always a range |
| calc | sum sign | arithmetic on the site's figures: totals, balance, clause ÷ value |
| no value | the word Unknown / Fee not found / Too few fees known / No fee, or the reported reason ("No release clause in the contract") | never 0, never an empty cell |

- It is a real button: tap, Enter or Space opens the slip; Escape, Tab past the end or a click outside closes it and focus returns. Touch area 44px high.
- The accessible name says label, value, kind and "show source".
- The slip: value, kind and what the kind means, best supported figure when there is a range, original currency, date (the source's, not the season's end), the page Wikipedia cites (`cited_url`), note, up to eight source links. On a phone it is a bottom sheet.
- `lo`/`hi` are shown as a range everywhere; sorting and bar lengths use `v`. A range that starts below zero is written "−€5m to €3m".
- Estimates and ratios lead with the likely value and add low–high in small: "€210m 115–370". "Our value" comes before any other value.
- A note that changes how a figure may be read is visible under it, not only in the slip: weak clause sources, net debt definitions, and the flags in `core.js` (`FLAG`): figures on another basis than the rest.
- `SHOW_FOTMOB = false` only hides. The data file still holds the values and photo links; strip them in `tools/build.py` if they must not be published.
- A new figure on a page must go through `X.fig`. Do not print a euro amount without it, except chart labels whose row has the figure. The headline on Overview is the one other exception: the same two figures follow it.

## Sums
`X.sum` counts the fees found of transfers, loans and used options, and any other deal that has a fee above 0. Free moves, releases, academy, retirements and
ended loans are not "missing". Every sum is shown with "n of t fees found". A side with no known fee is left out of the balance, and the coverage shows it. If the only known fees are zeros, the sum says "Too few fees known".
Received is gross: shares owed to third parties are not taken off, and the text says so. The Transfers page opens on summer 2026; the windows in `PARTIAL` (pages.js) carry a warning.
Seasons: summer 2026 and winter 2027 are 2026-27; "2025-26 winter" and "2026-winter" are both 2025-26.

## Charts
- Money in = green, to the right. Money out = ink, to the left. Side and words say it too; the two differ in lightness, so colour blindness does not matter.
- Income split: `--s-matchday`, `--s-broadcast`, `--s-commercial` pass the dataviz validator on white (worst pair ΔE 8.6); "Other" is grey. It shows shares of the parts the source lists, never of total income, because sources group lines differently; the source is named under each bar. Always with a legend, and the table is under it.
- Net debt is never ranked or charted. Profit on player sales is an accounting figure and never meets the transfer list. Wages on another basis are skipped in the clubs table when a comparable season exists.
- Squad limit by season: summer columns, second division hatched and labelled, a missing season stays an empty slot with "No figure". Winter figures, which can be negative, are in the table under it.
- Player value bar: ratio scale, dashed band = low to high, line = likely, square = clause, diamond = FotMob.
- Very large values are never cut. Overview groups clauses by amount. The scatters use ratio (log) axes and say so in words; dashed lines mark clause = value, 5× and 20×.
- Bars start at 0 and are linear.
- Axes run left to right in Hebrew. Text around them is right to left.
- Scatter: one Tab stop, arrow keys move, Enter opens; hover or tap finds the nearest point. A table with the same figures is on the page.
- A club without the figure is named under the chart heading, not dropped silently.

## Tables
`X.table`: sort buttons in the head, unknown always last, 40 rows then "Show more". At 760px and under rows become cards and sorting moves to a select.
The accounts table scrolls inside its own box with the first column fixed.

## Hebrew
`<html dir>` flips the layout; CSS uses logical properties. Numbers, ranges and minus signs sit in `.ltr` spans; names in `<bdi>`. Player names stay in Latin letters.
Amounts are written "60 מ׳ אירו". Language: `?lang=he`, then localStorage `fm-lang`, then English.

## Safety
All data text goes through `X.esc`/`X.bdi`; links through `X.url` (http and https only); pictures through `X.img` (http(s) or `assets/`). The test figures in the Method page are typed in `pages.js` (`TS`) from docs/research/values.json: update them if the model is run again.
Player photos load from FotMob's
server, as on RSoccer, without a referrer; until one loads, or if it fails, initials are shown.

## Addresses
`#/`, `#/clubs?by=revenue`, `#/club/<id>`, `#/transfers?q=&w=&club=&type=&min=`, `#/clauses?q=&club=&show=&year=`, `#/player/<pid>` (`x:<name>` without a pid), `#/method`.
