# Teaching the change of runway (9 December 2026; the user's go)

The user's decisions of 9 December: the trial world stays in the standard world, the trial-world network
(`../pupil_64_trial.pt`) goes forward, and the change of runway is to be taught next, the reshuffle after it being
where the losses are.

**The teacher first.** No network has been taught a change of runway from the teacher, so `teach --changes SHARE`
was added (a change drawn into that share of the sessions, at a minute between `--change-minutes`, 15 and 40 by
default). Before recording, the teacher was flown alone on the eight busiest practice hours in the decided world
(trial world, departures, the departure controller, the other traffic, from handover), with a change at minute 25
(`teacher/`, `python3 teacher/totals.py teacher/<prefix>`):

| Teacher alone, eight busiest hours, 202 arrivals | Losses between arrivals | With a departure | With other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| No change (`nochange_`) | 14 | 3 | 1 | 2 | 11 | 18.41 |
| Change, as the teacher was (`teacher_change_`) | 43 | 3 | 5 | 24 | 39 | 22.18 |
| Change, holds kept and adopted (`holds2_change_`, `teacher_change.json`) | 37 | 5 | 3 | 24 | 42 | 21.55 |

The teacher loses separation three times as often in a change as without one; the network kept with trying goes
from about one loss in these hours to eight. Traced (session 6): at the change every aircraft was handed over
afresh, the holding ones flying on straight, and the planner, taking them for new arrivals, released the top of the
WILLO stack down through four aircraft holding below it. Two options, off unless asked for: `fly`/`teach
--change-holds` keeps the aircraft holding at the change in their holds (as real ones would be), and the planner's
`"adopt_holders": true` takes them as holding from its first look, queued by height, with an aircraft coming down to
the stack from above them queued behind them. Together they take 43 losses to 37 here: the rest are of other kinds
(aircraft vectored across each other on the way to the new final, pairs too close on it). Recording a lesson from a
teacher this far from good would teach its faults, so the lesson waits for the teacher.

**The lesson recorded anyway, and flown** (`record_fit_and_fly.sh`, `../pupil_65_change.pt`, a candidate; `flown/`,
`python3 totals.py`). With the user's choice standing, the lesson was recorded from the teacher as it now is
(`teacher_change.json`, `teach --changes 0.9 --change-holds`): s32, the teacher alone on 100 hours of any traffic
(1,686 arrivals, 177 losses of separation), and s33, the trial-world network aboard on 100 busy hours, disturbed
(1,966 arrivals, 440). A network was fitted from the trial-world network over its lessons and these, four passes,
and flown on the eight busiest change hours with `--change-holds`, trying before it speaks:

| Eight busiest change hours, 202 arrivals | Losses between arrivals | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- |
| The trial-world network (no holds kept; `../stages456_decided`) | 7 | 13 | 4 | 22.13 |
| The change lesson's network (holds kept) | 11 | 8 | 3 | 21.45 |

| The trial-world network, holds kept (`trial_holds/`) | 6 | 12 | 3 | 22.92 |

Fewer go-arounds and a little quicker, but more losses of separation: as feared, it learnt the teacher's change.
Keeping the holds alone makes no difference that eight hours can show (6 losses against 7, 0.8 minutes an arrival
slower). Neither replaces anything; `--change-holds` stays off.
