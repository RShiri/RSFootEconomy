# Clauses, contracts, buy-backs and sell-ons: research notes

Data: `data/src/clauses.json`. La Liga 2026-27, checked 23 December 2026.

## What is in the file

| Club | Contract ends | Release clauses with a figure | Checked, no figure |
|---|---|---|---|
| alaves | 21 | 2 | 2 |
| athletic | 18 | 4 | 6 |
| atletico | 13 | 5 | 8 |
| barcelona | 25 | 12 | 8 |
| betis | 18 | 5 | 3 |
| celta | 13 | 1 | 5 |
| deportivo | 18 | 2 | 1 |
| elche | 16 | 1 | 0 |
| espanyol | 13 | 2 | 2 |
| getafe | 12 | 0 | 4 |
| levante | 11 | 1 | 1 |
| malaga | 19 | 0 | 2 |
| osasuna | 19 | 10 | 0 |
| racing | 14 | 1 | 2 |
| rayo | 11 | 2 | 1 |
| real-madrid | 22 | 9 | 8 |
| real-sociedad | 18 | 5 | 5 |
| sevilla | 16 | 5 | 2 |
| valencia | 17 | 3 | 2 |
| villarreal | 20 | 3 | 4 |

"Checked, no figure" includes Unai Simón and Mikel Jauregizar, who are reported to have no clause at all.
Rights are filed under the club where the player is now. For clubs outside La Liga, only the right is recorded.

## How it was read

- **Contracts:** mostly Wikipedia (fixed revisions, CC BY-SA 4.0, credit needed), which cites the club or the press for each date. The cited page was not opened for these; `cited_url` keeps its address. "Official" here means Wikipedia cites the club. Where only a length was given, the end date is worked out and the note says so. Newer renewals were taken from articles.
- **Clauses and rights:** figures read in the article itself. Most useful: El Gol Digital, fichajes.net, Futbol Fantasy, Soccerway / Flashscore, El Español, El Debate, Barça Universal, and the sites of Osasuna, Barcelona, Atlético, Real Sociedad and Betis.
- **Could not be read:** Marca, AS, Mundo Deportivo, El Correo, Deia, athletic-club.eus and realmadrid.com. Their reports are used only where another article quotes them.
- **Barcelona rights:** start from the La Masia page and its sources. Its sale-probability estimates were not imported.

## Weak spots

- Real Madrid's 1,000M clauses, and Pedri's and Gavi's, rest on one El Gol Digital list (11 September 2026) with no named source. For Barcelona the list implies the figure rather than stating it per player. Courtois, Tchouaméni and Valverde renewed after it.
- fichajes.net and TransferFeed collect reports. Records that rest on them alone are weak: Barrios, Jon Martín, Aramburu, Morante, Mikautadze, Gueye, De Frutos.
- Old reports on contracts that are still current: Moncayola (2021), Iñaki Williams (2019), Oyarzabal (2023), Isco (2023), Carmona (2024).
- Several Soccerway / Flashscore pages show no date, so only a year is given.
- "50% sold" was read as "50% kept" for Julio Díaz, Javi Boñar and Raúl Moro. Braga's 37.5% of Roberto Fernández is also the remainder.

## Conflicts

- Vivian: 60M (El Gol Digital) or 40M (fichajes.net).
- Héctor Fort: Barcelona keep 40% (Futbol Fantasy) or 50% (Romano).
- Toni Fernández buy-back: 23M then 35M (Sky Italia) or 10-15M (El Gol Digital).
- Tommy Marqués: the club confirms a buy-back; El Gol Digital says there is none; 60M may be his clause at Braga. No figure recorded.
- César Palacios: Real Madrid keep 30% (El Debate) or 50% (FootballTransfers). Jacobo Ortega: 50% or 30%.
- Ansu Fati: buy-back 28M or 29M. The club confirms a share; Football España says there is only a buy-back.
- Marc Casadó: one August report had him sold to Monaco. The club announced a loan to Deportivo, which is what is recorded.
- Blanco: 20M here; a later fichajes.net piece appeared with 15M in search but was not opened.

## Rights that are spent (not in the file)

Chema Andrés (Stuttgart to Brighton), Jan Virgili (Mallorca to Club Brugge, Barcelona got 40%), Víctor Muñoz, Mario Gila, Álex Jiménez, Álvaro Rodríguez and Miguel Gutiérrez.

## Missing

- No release clause found for anyone at Getafe. Elche, Levante, Racing and Celta have one figure each; Málaga none (Chupe's new clause was never published). The target of 6-8 clauses per club was met only at Real Madrid, Barcelona and Osasuna.
- Players on loan in La Liga have no contract end, except Casadó (end of loan). Among them: Lemar, Unai Núñez, Moscardo, Angeliño, Azón, Cajuste, Juan Cruz (Málaga), André Almeida, Sarr, Mujaid, Stassin and Abdoulaye Faye.
- No contract end for players whose only date found belongs to an earlier club, such as Pubill, Sørloth, Guedes, Buchanan, Deossa, Vlachodimos and Hartman.
- Samu (Porto): Atlético kept a share, but the figure was unclear, so he is left out.
- Rodrygo is in the 1,000M list but not in RSoccer's list of players, so he is left out.
