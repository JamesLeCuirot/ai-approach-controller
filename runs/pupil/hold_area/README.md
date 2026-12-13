# The hold area (13 December 2026)

**Why.** Every surprise flown on fresh hours with the standard of 12 December (`../stocktake_fresh`): a closed runway
and a change of runway are where the losses of separation are. The four fresh closed-runway hours that lost
separation, flown again with every position kept (`trace_closed.sh`, records in `traced_closed/`; the scored losses
found with `scripts/close_pairs.py`): most are at a stack, an aircraft in a hold changing level onto one passing close
to its stack, or onto another holding just below it (hour 1, 13); one was the approach cleared and cancelled over and
over while the runway was shut, then two aircraft sent away climbing together (hour 14); one a tight pair on the final
after the runway reopened (hour 11). The change hours' losses with carry-over were mostly at stacks too.

**The option.** `APPROACH_HOLD_AREA_NM` (off; c69fbab): with the model's look-ahead, an aircraft holding at a fix and
any other within this distance of that fix are taken to be separated by height alone, wherever their predicted tracks
put them, as a real hold's airspace is protected: the holder flies a racetrack some eight miles long.

**Round 1** (`fly_hold.sh`, 5 NM, records in `round1/`), against the standard on the same fresh hours:

| Fresh hours | Losses of separation, every kind | Landed | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Closed runway (seed 9401, 16 hours), standard | 6 | 355 of 363 | 6 | 7 | 22.86 |
| Closed runway, hold area | 3 | 358 of 363 | 7 | 11 | 21.85 |
| Change of runway (seed 9305, 32 hours), standard | 11 | 606 of 606 | 11 | 9 | 20.09 |
| Change of runway, hold area | 8 | 606 of 606 | 9 | 5 | 20.68 |

17 losses of separation against 11 together; fewer in 7 hours, more in 4. Not enough to tell from chance, so a
second round (`fly_hold2.sh`): a new set of 16 fresh closed-runway hours both ways, and the hours with mixed surprises
and with none from self-improvement round 1, to see that it does no harm elsewhere.

**Round 2** (`fly_hold2.sh`, records in `round2/`): a second set of 16 fresh closed-runway hours (seed 9411) flown both
ways, and round 1's fresh hours with mixed surprises (seed 9301, 32 hours) and with none (seed 9304, 16 hours) flown
with the hold area, against round 1's own flights of them. All the sets together:

| Fresh hours | Losses of separation, standard / hold area | Hours fewer / more | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Closed runway, set 1 (16) | 6 / 3 | 3 / 1 | 6 / 7 | 7 / 11 | 22.86 / 21.85 |
| Closed runway, set 2 (16) | 5 / 4 | 1 / 2 | 16 / 18 | 6 / 4 | 20.88 / 20.68 |
| Change of runway (32) | 11 / 8 | 4 / 3 | 11 / 9 | 9 / 5 | 20.09 / 20.68 |
| Mixed surprises (32) | 3 / 2 | 1 / 0 | 12 / 14 | 2 / 5 | 18.58 / 18.56 |
| Ordinary (16) | 0 / 0 | 0 / 0 | 1 / 2 | 0 / 0 | 17.02 / 17.03 |
| All 112 hours | 25 / 17 | 9 / 6 | 46 / 50 | 24 / 25 | |

Every set has as few or fewer losses with the hold area, and nothing else is worse beyond a go-around or two; every
aircraft landed that landed without it, and two more. But 17 against 25 over 112 hours is a difference that chance
alone would give about 29% of the time (each hour's difference given a random sign), so it is not proven. The user's
to decide.

**Round 3** (`fly_hold3.sh`, records in `round3/`): a third set of 16 fresh closed-runway hours (seed 9421) and a
second set of 32 fresh change hours (seed 9306), each flown both ways. Everything together, 160 fresh hours:

| Fresh hours | Losses of separation, standard / hold area | Hours fewer / more | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Closed runway, set 1 (16) | 6 / 3 | 3 / 1 | 6 / 7 | 7 / 11 | 22.86 / 21.85 |
| Closed runway, set 2 (16) | 5 / 4 | 1 / 2 | 16 / 18 | 6 / 4 | 20.88 / 20.68 |
| Closed runway, set 3 (16) | 4 / 5 | 1 / 2 | 18 / 15 | 4 / 3 | 21.03 / 21.27 |
| Change of runway, set 1 (32) | 11 / 8 | 4 / 3 | 11 / 9 | 9 / 5 | 20.09 / 20.68 |
| Change of runway, set 2 (32) | 10 / 5 | 6 / 3 | 11 / 8 | 11 / 7 | 20.33 / 20.45 |
| Mixed surprises (32) | 3 / 2 | 1 / 0 | 12 / 14 | 2 / 5 | 18.58 / 18.56 |
| Ordinary (16) | 0 / 0 | 0 / 0 | 1 / 2 | 0 / 0 | 17.02 / 17.03 |
| All 160 hours | 39 / 27 | 16 / 11 | 75 / 73 | 39 / 35 | |

A third fewer losses of separation, with go-arounds and pairs inside the spacing a little fewer too and the time
about the same; one set of the seven went the other way by one. A difference this size comes by chance about 20% of
the time. The user's to decide.
