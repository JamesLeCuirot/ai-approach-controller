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
