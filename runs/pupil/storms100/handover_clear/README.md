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

**What the losses were** (`traces/`: the six hours with a loss flown again from a frozen copy of fa4ec00, the standard
with handover clear, every position kept; each came out as recorded. `story_<hour>.txt` follows each pair for the two
and a half minutes before, with what each was told or refused; `close_pairs.py` lists every close pair.) None had
anything to do with the storms: the nearest cell was 14 to 30 NM away each time.

| Hour | Pair | What happened | Closest |
| --- | --- | --- | --- |
| 9 | BAW38W, EFW337J | Side by side 3.2 NM apart near the airport at 4,000 and 3,000 ft. The upper one was brought down to 3,000 ft and both turned onto final together. EFW337J went around | 2.5 NM, 0 ft |
| 21 | EFW7SN, EZY15WZ | Both coming down about 800 ft apart on converging tracks, one entering the WILLO hold | 0.5 NM, 874 ft |
| 26 | EZY31EJ, EZY75NK | A holder at TIMBA coming down at 1,400 ft/min onto an aircraft below it, taken out of the hold and slowed to 180 kt, which slowed its own descent | 1.7 NM, 764 ft |
| 38 | BAW25K, EZY47TQ | Two arrivals converging at the same level and sent down together side by side. Before it the network switched EZY47TQ between "hold at TIMBA" and "turn left" every 10 seconds for a minute and a half | 2.5 NM, 100 ft |
| 38 | EZY38UA, WUK636 | At 3,000 and 3,700 ft, just inside 3 NM | 2.96 NM in the positions kept, 696 ft |
| 58 | EZY34XH, EZY68WY | EZY68WY sent down from 11,000 ft towards EZY34XH coming the other way below it, which was coming down slowly. Stopped late at 9,000 ft | 2.6 NM, 864 ft |
| 58 | EZY12TB and the departure UBT70A | Sent straight down from FL150 to FL80 through the level at which the departure had levelled off | 2.8 NM |
| 81 | EZY6474, VLG77EC | VLG77EC sent down through the level of EZY6474 at 7,000 ft and turned across it. Its descent slowed as it slowed down | 2.6 NM, 897 ft |

Five of the eight (21, 26, the first of 38, the first of 58, and 81) are an aircraft sent down where the height between
it and another depended on how fast each came down, and one came down slower or faster than the look-ahead had it.
These are the kinds traced on hard hours on 5 and 6 December, which the level margin was built for.
