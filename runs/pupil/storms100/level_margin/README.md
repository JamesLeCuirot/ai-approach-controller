# The 100 storm hours with the safety check's level margin of 300 ft (18 December 2026)

The same 100 hours as `..` (seed 9604), flown with `--level-margin 300` from a frozen copy of fa4ec00 (the standard
on `main`, arrivals handed over clear of cells). The margin keeps back a level that would leave two aircraft changing
height less than 1,300 ft apart. It was built for the kind of loss that five of the eight in the standard's storm
hours were (`../handover_clear/traces`). `fly.sh` is the script as run.

| 100 storm hours | Level margin 300 ft | Standard | No storms (`../calm`) |
| --- | --- | --- | --- |
| Arrivals, landed | 1,926, 1,926 | 1,926, 1,926 | 1,926, 1,926 |
| Losses of separation | 6, in 5 hours (9, 58, 62, 70, 76) | 8, in 6 hours (9, 21, 26, 38, 58, 81) | 6, in 5 hours |
| between arrivals | 3 | 7 | 5 |
| with departures | 3 | 1 | 1 |
| Go-arounds | 6 | 3 | 5 |
| Pairs inside the spacing | 10 | 6 | 9 |
| Minutes per arrival | 17.66 | 17.78 | 17.53 |

The margin took the losses between arrivals from 7 to 3, and those in hours 21, 26, 38 and 81 went. But losses with
departures went from 1 to 3, and go-arounds and pairs inside the spacing rose. Over all it is level with the standard,
within what chance gives on 100 hours.

**The new losses** (`traces/`, flown again with every position kept; each came out as recorded):

- Hour 62: an arrival going round a cell 3 NM off was sent down past a departure the departure controller had stopped
  at 5,700 ft, then turned back towards it (2.7 NM, 977 ft).
- Hour 76: an arrival sent down from 10,000 ft across a departure's climb-out. The departure was stopped at 7,100 ft as
  the arrival came, at the level it was coming down through (2.9 NM, 131 ft).
- Hour 70: a catch-up from above. One arrival was slowed to 160 kt, which slowed its descent, and the one behind and
  above it closed to 842 ft at 2.6 NM. The margin judges levels, not speeds.

All three losses with departures in these runs (hour 58 in the standard, 62 and 76 here) were a departure the
look-ahead had climbing well above the arrival, which the departure controller stopped, as the arrival came, at the
level the arrival was coming down through. The safety check now has an option for it (`APPROACH_DEP_BAND`, ecc0e42):
a climbing departure is taken to be anywhere between where it is and where its climb takes it.
