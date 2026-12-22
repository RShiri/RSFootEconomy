# Club finances: coverage and sources (La Liga demo)

Checked 2026-12-23. Data: `data/src/finance.json`, 349 figures, 72 sources. All values EUR millions.

## Coverage
Each cell is 2024-25 / 2025-26. `o` official, `p` press or a third party's calculation, `e` our calculation, `-` not found.

| club | revenue | matchday | broadcast | commercial | other | transfer_income | wages | amortisation | costs | net_result | net_debt | budget 26-27 | limit 26-27 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| alaves | o/o | e/e | o/o | e/e | -/- | o/o | o/e | o/- | -/o | o/o | p/- | o | o |
| athletic | e/o | o/- | o/o | e/o | o/o | o/- | o/o | o/- | o/- | o/o | -/- | o | o |
| atletico | o/o | o/o | o/o | o/o | o/o | o/- | o/- | o/- | -/- | o/o | -/- | - | o |
| barcelona | o/o | p/o | p/o | p/o | -/o | -/o | p/o | -/o | -/o | o/o | o/o | o | o |
| betis | o/o | o/o | o/o | o/o | e/e | o/o | o/o | o/o | -/- | o/o | o/o | o | o |
| celta | o/o | e/e | o/o | e/e | -/- | o/o | o/o | o/o | -/- | o/o | o/- | o | o |
| deportivo | o/o | -/- | o/o | -/- | -/- | -/- | o/o | o/o | -/- | o/o | -/- | o | o |
| elche | o/p | o/p | o/o | o/p | -/- | o/- | o/p | -/- | -/- | o/- | p/- | - | o |
| espanyol | o/o | -/o | o/o | -/o | -/- | o/- | o/o | o/o | -/- | o/o | p/o | o | o |
| getafe | o/o | o/o | o/o | o/o | -/- | o/o | o/o | o/o | -/- | o/o | p/p | o | o |
| levante | o/o | o/o | o/o | o/o | -/- | o/- | o/- | o/- | -/- | o/o | p/- | o | o |
| malaga | o/o | o/- | o/o | o/- | -/- | o/- | o/- | o/- | -/- | o/o | p/- | o | o |
| osasuna | o/o | e/e | o/o | o/o | -/- | o/o | o/o | o/o | -/- | o/o | o/o | o | o |
| racing | o/o | e/e | o/o | e/e | -/- | o/o | o/o | o/o | -/o | o/o | -/o | o | o |
| rayo | o/- | o/- | o/o | o/- | -/- | o/- | o/- | o/- | -/- | -/- | p/- | - | o |
| real-madrid | o/o | p/o | p/o | p/o | -/- | o/o | e/p | -/- | -/- | o/o | o/o | o | o |
| real-sociedad | o/e | o/o | o/o | o/o | o/- | o/o | o/o | o/- | -/o | o/o | p/- | o | o |
| sevilla | o/o | o/o | o/o | o/o | o/o | o/o | o/o | o/- | -/o | o/o | p/o | o | o |
| valencia | o/o | o/o | o/o | o/o | o/o | o/o | o/o | o/o | -/- | o/o | p/- | o | o |
| villarreal | o/- | -/- | o/o | -/- | -/- | o/- | o/- | o/- | -/- | o/o | p/- | o | o |
| **found of 20** | 20/18 | 17/15 | 20/20 | 17/16 | 6/6 | 18/11 | 20/15 | 17/9 | 1/5 | 19/18 | 16/8 | 17 | 20 |

Second-division seasons (said in each note): Racing, Deportivo, Málaga in both; Elche, Levante in 2024-25.
`date` is the date of the source, not the end of the season. `league` holds the LaLiga television totals and our sum of the squad limits.

## Read before comparing clubs
- `revenue` excludes player sales, except Athletic 2025-26 (192.9 is total income; the note says so). Atlético 2025-26 (489) uses a wider base than 2024-25 (416.05; 442 on the wider base).
- `transfer_income` is the accounting profit on sales, not fees received. It must not be set against the transfer list.
- `wages` is all staff, except Athletic and Sevilla 2025-26 (squad only) and Barcelona 2024-25 (sports side, may include amortisation).
- `amortisation` is players' registrations only.
- `net_debt` has no common definition: LaLiga's rule (Betis, Celta, Racing, Osasuna, Barcelona), without the stadium loan (Real Madrid, Barcelona), or PSRwatch's borrowings less cash (`press`). Do not rank clubs by it.
- `budget_income` often includes player sales; turnover only at Celta, Espanyol, Getafe and Deportivo. Osasuna's was rejected by the members and is stored as proposed.
- `broadcast` includes UEFA money at Real Madrid and Barcelona, not at Atlético, Athletic or Betis (there it is in `other`). Rayo, Villarreal, Elche, Deportivo and Málaga 2025-26 show the LaLiga distribution only.
- For Real Madrid and Barcelona 2024-25 the split is Deloitte's and does not add up to the club's own revenue.

## Conflicts kept in lo/hi or in the note
Real Madrid revenue 24-25 (club 1,184.7, Deloitte 1,161); Barcelona 24-25 (964, 974.8; headline 994) and sales 25-26 (39.1, 43); Atlético 24-25 (416, Deloitte 454.5);
Osasuna result 24-25 (restated from +2.06 to -2.13); Levante result 24-25 (-15.3, -14.2); Málaga result 24-25 (3, 2); Sevilla 25-26 squad cost (67, 77.6, 98.1) and sales (29.6, 21.6);
Racing debt (8.6 after LaLiga adjustments, 35.4 before); Real Madrid budget (1,250.2; El Español printed 1,405 unexplained).

## Sources worth reusing
| source | what | updated |
|---|---|---|
| Clubs' own accounts (Real Madrid, Atlético, Betis, Celta, Osasuna, Racing, Espanyol, Villarreal, Athletic) | everything, best quality; some are scans | yearly, July to December |
| LaLiga squad limits, read in the press | `squad_limit` | September and after the winter window |
| LaLiga television distribution, read in the press | `broadcast` | yearly, December |
| 2Playbook, local papers | meetings and budgets | September to December |
| PSRwatch | filed accounts line by line, where a club gives no readable file. Quote with attribution, no bulk collection | yearly, when accounts are filed |
| Deloitte Football Money League | top clubs' split on one definition | yearly, January |

## Missing
- 2025-26 accounts: Rayo and Villarreal (only the result for Villarreal). Elche has a pre-close press estimate only.
- 2026-27 budget: Atlético, Elche, Rayo.
- Net debt 2025-26 for Alavés, Celta, Athletic (reports no financial debt), Atlético, Real Sociedad, Valencia (592.8 is gross debt), Levante (125.8 is total debt), Málaga, Deportivo, Villarreal, Elche, Rayo.
- Total costs: rarely published on one definition, so mostly left out.
- Getafe, Rayo, Elche and Levante keep their files on a LaLiga technology host (statics-maker.llt-services.com). Not opened, because LaLiga PDFs are off limits.
