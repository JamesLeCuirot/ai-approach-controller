# The 100 storm hours flown with no storms (17 December 2026)

A control for stage 6. The same 100 hours as `..` (seed 9604, the same arrivals, runway and traffic in every hour)
flown with no storm cells, from a frozen copy of fa4ec00 (the standard on `main`). `fly.sh` is the script as run.

| 100 hours | No storms | Storms, handed over clear (`../handover_clear`) |
| --- | --- | --- |
| Arrivals, landed | 1,926, 1,926 | 1,926, 1,926 |
| Losses of separation | 6 (5 between arrivals, 1 with a departure), in 5 hours (22, 50, 55, 58, 72) | 8 (7 between arrivals, 1 with a departure), in 6 hours (9, 21, 26, 38, 58, 81) |
| Go-arounds | 5 | 3 |
| Pairs inside the spacing | 9 | 6 |
| Minutes per arrival | 17.53 | 17.78 |

Without storms these hours have about as many losses as with them, and only hour 58 has one both ways. The storms cost
a quarter of a minute per arrival and add no more losses than chance gives. So what stops stage 6 passing is the losses
the AI has in hours as busy as these whatever the weather, about six in a hundred, or one in 320 arrivals. That is
the same thing that stands between stage 3 and its gate, and the traces in `../handover_clear/traces` show its kinds.
