# Round 5: how high the other aircraft may be

A live hour flown with the standard of 23 December lost separation with a departure that had been level at 5,300 ft and climbed
faster than guessed (`../round4`). The guess is the middle of what 20 aircraft like it did on other days. On eight days not in
that library (`climb_guess.py`), the height of a departure flying level was out by more than 1,000 ft:

| Ahead | From the middle | From the band between the lowest and highest tenth |
| --- | --- | --- |
| 1 minute | 14% | 1.8% |
| 1½ minutes | 30% | 4.0% |
| 2 minutes | 41% | 5.9% |

**The option** (`APPROACH_GUIDE_SPREAD_S`, 60 as standard from 25 December, off before): for this many seconds ahead, the traffic guide takes other aircraft to be anywhere in
that band. In the simulated hours it is for the other traffic only, as the simulated departure controller holds departures clear.

**No harm on the simulated hours.** Network alone, 80 judging hours, 1,540 arrivals (`cmp.py`); no difference is beyond chance:

| | Losses of every kind | Go-arounds | Minutes per arrival |
| --- | --- | --- | --- |
| Off | 68 | 40 | 18.05 |
| 60 s | 65 | 42 | 18.07 |
| 120 s | 73 | 44 | 18.15 |

**The two recorded live hours in shadow mode**, two sets of crews each, 74 arrivals, all landed:

| | Losses: arrivals / departures / other traffic | Go-arounds | Minutes per arrival |
| --- | --- | --- | --- |
| Off | 0 / 1 / 1 | 0 | 19.05 |
| 60 s | 0 / 0 / 1 | 0 | 18.66 |
| 120 s | 1 / 0 / 1 | 1 | 18.97 |

Four flights are too few to tell the settings apart. The loss with the climbing departure went with both. The loss between two arrivals
at 120 s came half an hour after the flights parted over one turn of another aircraft.

**A fault found in shadow mode.** The loss with other traffic is in all three rows, and it was not the AI's. An arrival judged and handed
over went back above the region's ceiling, was judged again as it came down, and was then taken for other traffic: it flew
beside the AI's own copy of it. It happened to three aircraft in the two hours (AUR5BM, EMC9, EZY28AX). Now an arrival stays one
(`approach/live/traffic.py`). The same four flights with that put right, 74 arrivals, all landed:

| | Losses: arrivals / departures / other traffic | Go-arounds | Minutes per arrival |
| --- | --- | --- | --- |
| Off | 0 / 1 / 0 | 0 | 18.92 |
| 60 s | 0 / 0 / 0 | 0 | 18.72 |

**With the look-ahead** (`pipe43.sh`), no harm either:

| 36 judging hours, 762 arrivals, with the look-ahead | Off (the standard) | 60 s |
| --- | --- | --- |
| Landed | 762 | 762 |
| Losses: arrivals / departures / other traffic | 0 / 1 / 0 | 0 / 1 / 0 |
| Close calls | 5 | 6 |
| Go-arounds | 2 | 3 |
| Pairs landing too close | 5 | 5 |
| Minutes per arrival | 18.69 | 18.76 |

The gain is for shadow mode, where no departure controller holds a departure clear of the AI's copies. It was built after seeing the loss it
cures, so those two live hours cannot show that it holds in general. **Part of the standard at 60 s from 25 December 2026 (the user's
decision).**
