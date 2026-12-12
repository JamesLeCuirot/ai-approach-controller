# Self-improvement round 1 (11 and 12 December 2026)

The user's direction of 11 December: keep improving every area, with recursive self-improvement where it helps.

**The round.** The standard of 11 December (the trial-world network `pupil_64_trial` with its pair, trying, the
decided world, the stall guard, the runway-change cutoff and climb-out check, the `built` stack rule) flew 80
training-day hours with surprises (`fly.sh`; seeds 9301 to 9304; days `train` and `train2`, 13 arrivals or more; never
the practice or test hours), every look kept. Records in `flown/`:

| 80 training hours | Arrivals | Landed | Losses of separation (between arrivals / with departures / with other traffic) | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| Mixed surprises (32) | 647 | 645 | 3 (2 / 1 / 0) | 12 | 2 | 18.58 |
| A change of runway (16) | 293 | 293 | 9 (6 / 2 / 1) | 5 | 5 | 19.25 |
| Storms (16) | 289 | 289 | 0 | 1 | 1 | 16.84 |
| Ordinary (16) | 288 | 288 | 0 | 1 | 0 | 17.02 |

79 flights (all but the one with 2 losses of separation between arrivals) were made ready as flown (`pupil tried`): 28,598 steps, 7,799 answers held
after trying, 6,088 aircraft and kinds of answer weighed among changes tried.

**Four networks taught from it, and what they did on the eight busiest closed-runway hours** (against the standard on
the same hours, `scripts/cmp_rules.py`; records in `networks_flown/`):

| Network | Hours | Losses of separation | Go-arounds | Minutes per arrival | Aircraft held |
| --- | --- | --- | --- | --- | --- |
| `pupil_65_round1`: the standard taught 4 more passes, the round added | 5 | 1 (standard 0) | 4 (6) | 26.70 (22.86) | 56 (32) |
| control: the standard taught 4 more passes, no round | 6 | 3 (0) | 5 (7) | 26.06 (22.68) | 54 (36) |
| `pupil_66`: as 65, without the steps the surprise network flew | 4 | 4 (0) | 2 (3) | 23.87 (21.22) | 32 (18) |
| `pupil_67_round1`: the standard's own fit repeated, the round added | 8 | 18 (0) | 11 (7) | 27.59 (23.62) | 78 (59) |

`pupil_65` also flew 5 landing-rate hours: 1 loss of separation against none. The control showed that teaching the
finished network on (the learning rate's warm-up run again) makes it worse with no round at all, so the fair test is
the standard's own fit repeated with the round added. That fit is seeded and repeatable: done again without the
round it gave `pupil_64_trial` to the last bit (`refit.sh`). With the round it gave `pupil_67_round1`, which on the
closed-runway hours had 18 losses of separation against none, 12 of them in one hour (session 17), where it held 23
aircraft and landed 21 of 26.

**What it means.** Learning from its own flying this way does not improve the network, as with the two rounds of 3
December. The closed-runway hours also show how much a network changes with its lessons: four networks, each a small
change from the standard, all lost separation there where the standard did not. None is kept as the standard; the
two networks of the round are on the branch (`../pupil_65_round1.pt`, `../pupil_67_round1.pt`) for the record.

(12 December: the losses with departures and with other traffic are counted apart from those between arrivals, and
the first version of this table left them out.)
