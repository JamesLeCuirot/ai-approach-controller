# The same 100 hours with no storms, with the level margin and the departure band (18 December 2026)

The 100 hours of `..` (seed 9604) flown with no storm cells, the safety check's level margin of 300 ft and its
departure band (`APPROACH_DEP_BAND=1`), from a frozen copy of ecc0e42. `fly.sh` is the script as run. Against the
control (`../calm`: the same hours, no storms, the standard on `main`):

| 100 hours, no storms | Margin and band | Standard |
| --- | --- | --- |
| Arrivals, landed | 1,926, 1,926 | 1,926, 1,926 |
| Losses of separation | 4, all between arrivals, in 4 hours (10, 26, 55, 58) | 6 (5 between arrivals, 1 with a departure), in 5 hours (22, 50, 55, 58, 72) |
| Go-arounds | 2 | 5 |
| Pairs inside the spacing | 6 | 9 |
| Minutes per arrival | 17.57 | 17.53 |
| Departures' wait, minutes each | 1.96 | 1.93 |

Over the 200 hours, with storms (`../margin_band`) and without, the margin and the band had 7 losses of separation
against 14, 7 go-arounds against 8 and 17 pairs inside the spacing against 15, at the same time per arrival. Seven
hours had a loss with the standard and not with these two; two had one the other way round.
