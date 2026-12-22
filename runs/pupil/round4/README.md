# Round 4: the network could not see the aircraft it does not control

Until 22 December 2026 the network's picture had a row for each arrival and, of the departures, only how many were
waiting to go. A departure in the air, or a Heathrow flight crossing overhead, was invisible to it. Whatever kept its
arrivals clear of them came from outside it: the safety check, which refuses an instruction, and the look-ahead, which
looks at a few changes every half minute. No lesson so far could have taught it to avoid them.

## The guide

`approach/ai/traffic.py`, `APPROACH_TRAFFIC_GUIDE=known` (off). For each arrival, every ten seconds, it works out whether what
the network wants would lose separation with a departure or other traffic in the next three and a half minutes, going by
where they are likely to go (no foresight). If so it makes the smallest change of level or heading that stays clear.
`APPROACH_GUIDE_PAIRS_S=120` does the same for two arrivals up to two minutes ahead.

80 ordinary judging hours, 1,540 arrivals, the network alone (no look-ahead), without foresight (`hours.json`):

| | Today's network | With the guide, pairs of arrivals 120 s ahead |
| --- | --- | --- |
| Losses between arrivals | 110 | 56 |
| Losses with departures | 45 | 6 |
| Losses with other traffic | 25 | 2 |
| Every loss | 180 | 64 (t -7.4) |
| Close calls | 136 | 103 |
| Go-arounds | 39 | 38 |
| Pairs inside the spacing | 114 | 109 |
| Not landed | 6 | 7 |
| Minutes per arrival | 17.99 | 17.87 |

Without the pairs (`guide2`, 29 hours) the losses with traffic went but those between arrivals rose (30 to 42). Pairs 60 s
ahead: 21. Knowing where the traffic really went (`guide_real`) was no better than guessing: 4 losses with traffic over 51
hours, against 7 over 46.

Of the losses between arrivals that are left, four in five are between two aircraft established on the final approach:
spacing, which the guide does not look at. Between two aircraft being vectored there are next to none.

## Eyes, and lessons

`Pupil.eyes`: 25 more columns for each arrival (`approach.ai.traffic.columns`), how soon it would lose separation with the traffic
as it has been told, at each level from 3,000 to 14,000 ft, and on each twelfth of the compass. They start counting for
nothing (`open_eyes`), so a network given them answers as it did. `collect.py` flies the network alone with the guide on
training hours and keeps every step; `learn4.py` teaches the answers the guide changed and holds everything else to the
network's own odds.

The scripts are kept as they were run, with the paths of the machine they ran on.
