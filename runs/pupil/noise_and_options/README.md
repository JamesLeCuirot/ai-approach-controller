# How much a flight moves on chance, and the options measured against it (13–15 December 2026)

**The control.** `APPROACH_TRY_RESEED` (1bdbff6, off) draws trying's crews for its copies from another seed and
changes nothing else. The standard (5e3a1b4, the hold area) flown so on the 48 fresh hours the hold area was chosen
on (16 closed-runway hours, seed 9401; 32 change hours, seed 9305), twice (`fly_reseed.sh reseed`,
`fly_reseed2.sh reseed2`; records in `flown/`), against its own flights of them (`../hold_area/round1`):

| The standard, 48 fresh hours | Losses of separation | Hours with one | Most in one hour | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| Its own flights (the hold area's round 1) | 11 | 9 | 2 | 16 | 16 | 21.04 |
| Reseeded once | 40 | 15 | 13 | 16 | 9 | 20.73 |
| Reseeded twice | 23 | 11 | 8 | 13 | 14 | 20.73 |

The same controller on the same hours: 11, 40 and 23 losses. Most of it comes in cascades, an hour with many: the
closed-runway hour 1 has now been flown nine ways, with 0 to 13. Its own flights are also the luckiest of the three,
as the hold area was chosen on these hours. A difference of a few losses on 48 hours, or of a third on 160, cannot be
told from chance here.

**The cascade, traced** (`trace_jam.sh`; `jam/`): the reseeded flight of closed-runway hour 1 flown again with
every position kept. With the runway shut, arrivals kept coming; by 40 minutes both stacks were full from FL70 to
FL150 with levels doubled (three at FL150 at TIMBA), and they stayed so for an hour. All 13 losses were in the
stacks: pairs at one level drifting within three miles, and climbs and descents through others' levels.

**The options, each flown once on the same 48 hours** (losses / hours with one / most in one hour):

| | Closed runway, 16 hours | Change of runway, 32 hours | All 48 |
| --- | --- | --- | --- |
| The standard (own, reseeded once, twice) | 3 / 19 / 6 | 8 / 21 / 17 | 11 / 40 / 23 |
| No closer (`APPROACH_NO_DEEPER=1`) | 3 in 3 hours, most 1 | 6 in 5 hours, most 2 | 9 in 8 hours |
| Look soon (`--look-soon`) | 8 in 5, most 4 | 9 in 4, most 5 | 17 in 9 |
| Flow control (`APPROACH_FLOW_CAP=8`) | 10 in 4, most 7 (reseeded: 6 in 4, most 2) | | |
| Route check, speed check | stopped after 30 and 28 hours: 11 and 13 losses | | |

The rule against making a predicted loss closer is below all three flights of the standard, and had no cascade.
Flown again reseeded (`deeperr`), it did cascade on the closed hour 1 (9 losses, the control 13 on the same draws)
and had 4 on change hour 15 (the control 8). Finished on 15 December, the rule's two flights against the standard's
three on the same 48 hours:

| 48 fresh hours | Losses of separation | Hours with one | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| The standard: own flights, reseeded once, twice | 11, 40, 23 (mean 25) | 9, 15, 11 | 16, 16, 13 | 16, 9, 14 | 21.04, 20.73, 20.73 |
| No closer: on the standard's draws, on the first reseed's | 9, 27 (mean 18) | 8, 14 | 22, 19 | 12, 17 | 21.18, 20.78 |

On the same draws it had fewer losses both times (9 against 11, 27 against 40); hour by hour on the first reseed's
draws it was better in 9 hours and worse in 3, on the standard's in 7 and 6. The gain is mostly in the cascades
(the closed hour 1 with 9 against 13, change hour 15 with 4 against 8), not in fewer hours with a loss, and it costs
some five go-arounds in 48 hours. A third fewer losses on the mean, but with this much noise not proven.

No harm elsewhere: on the hold area's fresh hours with no surprise (seed 9304, 16 hours) the rule flew as the standard
did (no loss, 2 go-arounds, 17.04 against 17.03 minutes per arrival), and on those with mixed surprises (seed 9301,
32 hours) it had 3 losses against 2, 13 go-arounds against 14, 4 pairs inside the spacing against 5, 18.58 against
18.56 minutes.

Flow control as built
(a stack counted full at eight holding or bound for it) does not stop the cascades.
