# The 100 storm hours with the level margin and the departure band (18 December 2026)

The same 100 hours as `..` (seed 9604), flown with the safety check's level margin of 300 ft (`--level-margin 300`)
and its departure band (`APPROACH_DEP_BAND=1`: a climbing departure is taken to be anywhere between where it is and
where its climb takes it) from a frozen copy of ecc0e42 (the standard on `main`, with the band added, off by
default). `fly.sh` is the script as run. A container restart stopped it after 12 hours; the four half-flown hours were
cleared and the chains started again, skipping those done.

| 100 storm hours | Margin and band | Margin alone (`../level_margin`) | Standard (`../handover_clear`) |
| --- | --- | --- | --- |
| Arrivals, landed | 1,926, 1,926 | 1,926, 1,926 | 1,926, 1,926 |
| Losses of separation | 3, in 2 hours (9, 58) | 6, in 5 hours | 8, in 6 hours |
| between arrivals | 2 | 3 | 7 |
| with departures | 1 | 3 | 1 |
| Go-arounds | 5 | 6 | 3 |
| Pairs inside the spacing | 11 | 10 | 6 |
| Minutes per arrival | 17.65 | 17.66 | 17.78 |
| Instructions kept back | 4,971 | 5,062 | 4,336 |

The band took away the two losses with departures that the margin had brought (hours 62 and 76). The losses left are
in hours 9 and 58, which have them in every way these hours have been flown: in hour 9 two arrivals are turned onto
final together, and in hour 58 the arrival that meets the departure was cleared down nearly three minutes before,
beyond the look-ahead, so there was no later instruction for the band to keep back.

Losses went from 8 to 3, but go-arounds rose from 3 to 5 and pairs inside the spacing from 6 to 11. Each loss the
standard had and this did not (hours 21, 26, 38 and 81) is one hour, and the calm control (`../calm`) shows how much an
hour changes by chance, so the two together are being flown on the same 100 hours with no storms, against the
control's 6 losses.
