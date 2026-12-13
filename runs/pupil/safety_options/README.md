# What the hold area leaves, and four safety-check options (13 December 2026)

**Traced.** The fresh hours that still lost separation in the standard with the hold area (27 losses in 20 hours over
the 160 fresh hours of `../hold_area`), flown again by the standard (5e3a1b4) with every position kept
(`trace_hold.sh`; records in `traced_standard/`, the live log's losses sorted by `scripts/loss_kinds.py` in
`traced_standard/loss_kinds.txt`, each told with `scripts/loss_story.py`). Every one came out as it was flown. 16 hours
were traced before the rest were stopped (the four of the third closed-runway set were not). Of their 18 losses:

| What happened | Losses |
| --- | --- |
| Caught from above: the higher of two coming down faster than the lower, often after a speed was changed (an aircraft slowed comes down more slowly) | 7 |
| An aircraft sent to a fix or to hold at it, at a level another held at there, or both sent to one fix at one level | 5 |
| Two already inside the minima made closer: a turn or a level change let through because the loss it worsened was already predicted | 3 |
| One already in one predicted loss (two at one level in a stack) given a level onto a third | 1 |
| A climb after an approach was cancelled, into one level below | 1 |

Each points at a gap in the safety check. It only blocks an instruction that brings a first loss of separation sooner,
so one already in a predicted loss can be given anything that does not bring that one sooner. Instructions to fly to
a fix or to hold at it are not checked, and in `fly` speeds are not checked at all.

**The options** (all off; e50f736, bf88b95), each an environment variable read by the safety check with the model's
look-ahead:

- `APPROACH_NEW_PARTY=1`: an instruction is also blocked where it brings a loss with an aircraft there is none with
  without it.
- `APPROACH_CHECK_ROUTES=1`: an instruction to fly to a fix or hold at it is checked as a heading towards it would be
  (the level margin's third rule, alone).
- `APPROACH_SPEED_CHECK=1`: speeds are checked (SafetyCheck.speed_check, which `fly` never set).
- `APPROACH_NO_DEEPER=1`: where a loss with the same aircraft is predicted both ways, an instruction is still blocked if
  it brings the two closer at their closest (distance and height each as a share of its minimum, taken together) by
  more than a tenth.

**The first three together, on the loss hours** (`fly_party.sh all`; records in `screen_all/`): stopped after five
hours, with 10 losses against the standard's 7 on the same hours. Hours picked for having losses should favour any
change, so this is harm. Two of them flown again with every position kept (`trace_party.sh`; `traced_all/`): the new
party rule kept aircraft from leaving a level they shared with another in a stack, because the level they would go to
held a third, and the pairs drifted together; and the route check, looking two minutes ahead, did not see an aircraft
sent to TIMBA from 40 NM away at a level a holder there was at. The new party rule is dropped.

**Each of the other three alone** is being flown on 48 fresh hours (the closed-runway set, seed 9401, and the first
change set, seed 9305), against the standard's own flights of them (`../hold_area/round1`).
