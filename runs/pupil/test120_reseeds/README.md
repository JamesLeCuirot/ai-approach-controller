# The 120 test hours flown three ways (14–15 December 2026)

The user's go of 14 December: the 120 test sessions (seed 2026, kept back for testing) flown twice more with the
standard that was flown on them on 12 December (`../fly_test120_44.sh`; record `../test120_44_standard_12_december.csv`),
trying's draws of crews taken from another seed and nothing else changed (`APPROACH_TRY_RESEED` 1 and 2;
`fly_test_reseed.sh`, from 1bdbff6 with the hold area off, as that standard had none). Flown first with no reseed on
session 0, which came out as the record did to the last figure. Nothing was chosen or tuned on these flights; they
show how far the benchmark's numbers move on chance alone.

| 120 test sessions, 1,785 arrivals | Landed | Losses of separation between arrivals | with a departure | with other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- | --- |
| The standard of 12 December, as flown that day | 1,785 | 2 | 1 | 0 | 3 | 3 | 17.11 |
| The same, reseeded once | 1,785 | 4 | 0 | 1 | 0 | 6 | 17.10 |
| The same, reseeded twice | 1,785 | 0 | 0 | 1 | 2 | 12 | 17.16 |
| The real controllers, the same hours scored by the same code | 1,785 | 4 | 5 | 0 | 14 | | 17.8 |

Over the three flights the network had 1 to 5 losses of separation of every kind (3, 5 and 1) against the real
controllers' 9, 0 to 3 go-arounds against their 14, and 17.10 to 17.16 minutes per arrival against 17.8. Every
arrival landed in all three. No hour lost separation in more than one of them: the record's were sessions 43, 74
and 59, the first reseed's 32, 53, 57, 113 and 119, the second's 107. Pairs landing inside the spacing moved most,
from 3 to 12. So on ordinary traffic the comparison with the real controllers holds on every flight, and a single
flight's count of losses is good to within a few.
