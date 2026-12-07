# Stage 2's intercept gate: every intercept at 45 degrees or less (7 December 2026)

`scripts/intercepts.py` reads each localiser capture from a saved flight (the `.npz` beside a flight's `.csv`):
the heading the aircraft was told to close with the final approach, and its track, at the step before the capture
(an aircraft is followed from step to step by where it is and how high).

**Without a rule.** Alone, the network kept and the planner never told a closing heading of more than 31 degrees
(184 and 205 intercepts on the eight busiest practice hours). With trying, on 15 flights of those hours (394
intercepts), 7 were told more than 45 degrees and 9 tracked more than 45 degrees: headings trying tried (10 and
20 degrees either side for an aircraft turning in), and an aircraft turned in from a base leg in the same breath as
its clearance, which caught the localiser while still turning.

**The rule** (`APPROACH_INTERCEPT_MAX_DEG=45`, off unless set; `approach/controllers/safety.py`, `_intercept`).
The safety check refuses a heading that would close with the final approach more steeply than 45 degrees for an
aircraft cleared for the approach that would reach the line within two minutes, and a clearance within a minute
of the line for an aircraft whose heading told or track flown, the steeper of the two, closes more steeply.

The eight busiest practice sessions, the network kept trying before it speaks with the rule (`fly.sh`, from the
frozen worktree `aac-int-fly`): `int_session_<n>_practice.csv`, beside the same sessions without it
(`../practice_33_network_taught_on_with_hard_hours_trying.csv`):

| Eight busiest sessions, 202 arrivals | Losses of separation | Go-arounds | Pairs inside the spacing | Minutes per arrival | Instructions refused | Intercepts over 45 degrees (told / track) |
| --- | --- | --- | --- | --- | --- | --- |
| Without the rule | 0 | 3 | 3 | 18.13 | 143 | about 2% |
| With the rule | 0 | 3 | 4 | 18.08 | 527 | 0 / 0 of 205 (steepest 39 / 45) |

Every intercept at 45 degrees or less, at no cost in time, losses of separation or go-arounds; the network
answers the instructions refused with others. (A first form, which checked a clearance against the heading told
only, let one through at 56 degrees told and 82 of track in session 17; it was put right before these flights.)
Whether it becomes standard is the user's to decide.
