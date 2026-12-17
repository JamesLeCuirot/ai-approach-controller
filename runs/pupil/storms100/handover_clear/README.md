# The 100 storm hours again, with arrivals handed over clear of cells (17 December 2026)

The user's decision on the cell entries (17 December): an arrival whose way ahead at handover runs into a storm cell is
handed over already on the heading its crew would take round it, as if the crew had been deviating before the
boundary. Cells stay as drawn. Built as `APPROACH_HANDOVER_CLEAR=1` at 8060702 (off unless set; it acts only with
`--crews-avoid` and storms). The same 100 hours as `..` (seed 9604) flown with it on, from a frozen copy of 8060702;
`fly.sh` is the script as run.

| 100 fresh storm hours | Standard (31781e2) | Handed over clear of cells |
| --- | --- | --- |
| Arrivals, landed | 1,926, 1,926 | 1,926, 1,926 |
| Aircraft into a cell | 9, in 6 hours | 0 |
| Losses of separation | 8 (7 between arrivals, 1 with a departure), in 7 hours | 8 (7 between arrivals, 1 with a departure), in 6 hours |
| Go-arounds | 5 | 3 |
| Pairs inside the spacing | 7 | 6 |
| Minutes per arrival | 17.72 | 17.78 |
| Weather deviations | 355 | 370 |

Every entry went. The six hours that had them (34, 49, 55, 57, 58, 97) now have none, and no other hour gained one.

The losses didn't change in number. 45 of the 100 hours came out exactly as before, and 21 differ in a count or by more
than a minute per arrival. Hours 11 and 30 lost their loss and hour 21 gained one. Hour 38 went from 1 loss to 2 and
from 19.5 to 25.0 minutes per arrival. Hours 9, 26, 58 and 81 kept theirs. So the change takes away the entries and
leaves the losses as they were, give or take the reshuffle any change to an hour brings.

Stage 6's gate (no aircraft into a cell, no loss of separation) still isn't met, now on the losses alone.
