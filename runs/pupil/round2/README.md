# Teaching round 2 (19 and 20 December 2026)

The user's go of 19 December: teach the network. The change of runway is where the standard loses separation most
(about one loss in every four hours with a change), so the round was aimed there.

**The lessons.** The standard of 18 December flew 48 training-day hours with a change of runway at minute 25 (`fly.sh`;
seed 9802; days `train` and `train2`, 13 arrivals or more), every look kept. It had 10 losses of separation and 20
go-arounds. Two hours (sessions 8 and 23) were left out of the lessons, because their real traffic is among the 32
hours used to judge. From the rest, only the steps from 5 minutes before the change to the end of the hour were kept
(`pupil tried --around-change-s 300`):

- `all_change`: 46 hours, 4,277 aircraft and kinds of answer where trying weighed changes, 2,427 of them where a
  change was worth making;
- `clean_change`: the 27 hours with no loss of separation and no go-around, 7,384 steps of the network's own flying.

**Two taught networks** (`learn.sh`), each the standard's own fit (from `pupil_32_hard_hours`, its five lessons, 4
passes, seed 0) with the round added:

- `r2t` learnt the tries only. On tries kept out of its lessons it came to prefer a change worth making 30% of the
  time, against 7% before (round 1's networks reached about 12%), but it also left alone fewer aircraft that were
  best left alone (65% against 87%);
- `r2c` learnt the clean flying as well.

**Controls** (`fit_seeds.sh`, `pupil fit --seed`): the standard's own fit again with seed 0 gave `pupil_64_trial` to
the last bit. Seeds 1, 2 and 3 are the same lessons with other draws.

**The screen** (`fly_net32.sh`): each flew the 32 change hours the standard had 8 losses of separation on (seeds 9505
and 9705, 16 each), in the standard of 18 December with only the network changed. `blend012` is the standard and
seeds 1 and 2 flown as one, their answers averaged (`fly --blend`). Records in `screen/`; `scripts/cmp_change32.py`:

| 32 change hours, 665 arrivals | Landed | Losses of separation | Hours with one | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| The standard (seed 0) | 665 | 8 | 7 | 9 | 2 | 18.92 |
| The old standard, trying reseeded | 665 | 7 | 6 | 3 | 6 | 19.09 |
| Seed 1 | 664 | 1 | 1 | 5 | 7 | 19.40 |
| Seed 2 | 665 | 0 | 0 | 12 | 4 | 19.16 |
| Seed 3 | 665 | 9 | 8 | 8 | 4 | 19.32 |
| Blend of seeds 0, 1 and 2 | 665 | 2 | 2 | 8 | 6 | 19.15 |
| `r2c` (clean flying and tries) | 663 | 6 | 6 | 23 | 2 | 23.44 |

`r2t` was stopped after 5 hours: 3 losses of separation, 5 go-arounds, 104 of 110 landed and 33.59 minutes an arrival,
against the standard's 2, 0, 110 and 18.14 on the same hours. It held aircraft far too readily.

**What it shows.** Neither way of teaching helped. Learning the tries made the network hesitant, and the clean flying
did not cure it: `r2c` lost separation less than the standard but sent 23 aircraft round and was four and a half
minutes slower an arrival.

The seed of a fit matters more. With the lessons the same, two of the four seeds handle a change of runway well (1
and 0 losses in 32 hours) and two do not (8 and 9). The standard is one of the two that do not. The good seeds send
more aircraft round and land a few more pairs inside the spacing, and they are about a quarter of a minute slower an
arrival. The blend sits in between.

These hours chose the good seeds, so they were confirmed on hours nothing was chosen on.

**The confirmation** (`confirm.sh`; records in `confirm/`). The standard, seeds 1 and 2 and their blend flew 31 fresh
change hours (seed 9806, 32 drawn, session 4 left out because its real hour had been used):

| 31 fresh change hours, 612 arrivals | Landed | Losses of separation | Hours with one | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| The standard (seed 0) | 612 | 8 | 7 | 4 | 7 | 20.06 |
| Seed 1 | 612 | 6 | 5 | 3 | 3 | 19.20 |
| Seed 2 | 612 | 5 | 5 | 9 | 5 | 19.24 |
| Blend of seeds 0, 1 and 2 | 612 | 4 | 4 | 8 | 3 | 20.02 |

On the fresh hours the gap mostly closes. The 1 and 0 losses of seeds 1 and 2 on the screen were largely the luck of
being the best on the hours that chose them. All three still had fewer losses of separation than the standard, but 4
to 6 against 8 is within chance. Over all 63 change hours the standard had 16, seed 1 had 7, seed 2 had 5 and the
blend 6. The standard looks a little weaker at a change of runway than its siblings. How much weaker these hours
cannot say.

Any of them would also have to be checked on every other kind of hour, and on the 120 test hours, before it could
replace the standard. That is the user's decision.

**The no-harm check** (the user's go of 20 December, "Check the blend"; `noharm.sh`; records in `noharm/`;
`scripts/cmp_noharm.py`). The blend flew every other kind of hour the standard has records for, in the same setup:

| Hours | Losses of separation, blend / standard | Go-arounds, blend / standard | Minutes per arrival, blend / standard |
| --- | --- | --- | --- |
| 48 practice hours | 0 / 1 | 0 / 0 | 17.00 / 17.16 |
| 16 with a closed runway | 2 / 3 | 9 / 8 | 21.49 / 21.89 |
| 16 with a landing rate | 1 / 0 | 2 / 2 | 19.94 / 19.57 |
| 16 with an emergency | 2 / 0 | 0 / 0 | 17.79 / 17.78 |
| 16 with storms | 2 / 1 | 3 / 2 | 17.70 / 17.49 |
| All 112 | 7 / 5 | 14 / 12 | 18.38 / 18.41 |

The blend is level with the standard on these hours: 7 losses of separation against 5 is within chance, with the same
time an arrival. With the 31 fresh change hours (4 against 8), it comes to 11 against 13 over 143 hours. It is no
worse than the standard anywhere that can be measured, and no clearly better either. It answers three times over, so
it flies more slowly. It does not replace the standard.
