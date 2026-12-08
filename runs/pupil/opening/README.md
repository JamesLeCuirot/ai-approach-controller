# The opening lesson (8 December 2026)

Every lesson the networks had begun once the first arrival of a session was within reach (on the downwind, the base
leg or cleared): the planner flew the arrivals alone until then, a median of 5 minutes into a practice session. Flown
from each arrival's handover (`fly --from-handover`), the network kept lost separation on surprise hours where it had
not, in sessions 35 and 7 (`../stages456_handover_bottom`), the first minutes of a session it had never been shown.

`../pupil_63_opening.pt` (with `pupil_63_opening.teacher.json`): fitted from the network kept by
`record_and_fit.sh`, four passes over its ordinary lessons (s6 alone, s7 aboard, s8 hard aboard) and two sets
recorded with `teach --from-handover`: s28, the teacher alone on 100 hours of any traffic (1,569 arrivals), and s29,
the network kept aboard on 100 busy hours with disturbances (1,883 arrivals). Its log is `fit_pupil_63_opening.log`.
Not to replace the network kept without the user's decision.

**First test** (`fly_first_test.sh`; `opening_<arm>_<n>.csv`, `kept_practice_35.csv`): flown from handover with
trying (no stack-order rule), on the sessions where the network kept lost separation flying from handover; the
network kept's flights are `../stages456_handover_bottom/isolation/fh_<arm>_session_<n>.csv`.

| From handover | The network kept | The opening network |
| --- | --- | --- |
| Emergency, session 35 | 1 loss of separation, 18.7 minutes an arrival | none, 18.7 |
| Change of runway, session 35 | 1, 24.8 | none, 21.7 |
| Change of runway, session 7 | 1, 20.8 | none, 17.8 |
| Runway closed, session 35 | 1, 26.7 | 2, 27.2 |
| Ordinary, session 35 | none, 18.3 | none (1 go-around), 18.4 |

Three of the four losses gone, one session worse.

**On every surprise** (`../stages456_opening`): 9 losses of separation against the network kept's 11 flown the same
way (from handover, with the `bottom` rule), 11 go-arounds against 26.

**On the 48 ordinary practice hours** (`practice48/`; departures, the departure controller and the other traffic,
trying with the turns away from traffic, from handover; the network kept the same way: `../stage3/from_handover`):

| 48 practice sessions, 753 arrivals | Losses of separation between arrivals / with a departure / with other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival | Departures' wait | Departures held |
| --- | --- | --- | --- | --- | --- | --- |
| The network kept | 0 / 0 / 0 | 2 | 1 | 16.96 | 1.34 | 56, 168 minutes |
| The opening network | 0 / 1 / 0 | 4 | 2 | 17.21 | 1.14 | 59, 174 minutes |

Session 35, the one that had come out 2.7 minutes an arrival slower with the network kept from handover, took 18.7
against 21.1. Elsewhere it was a little worse: a loss of separation with a departure (session 17), two go-arounds and
a pair inside the spacing more, a quarter of a minute an arrival slower. Better with the surprises, a little worse on
ordinary hours: not a replacement for the network kept as it is.
