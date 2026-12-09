# The trial-world lesson (9 December 2026; a candidate)

The test hours were flown in the world the user decided on 8 December (the trial world, with departures, the
departure controller and the other traffic, the network flying from handover), and on the practice hours the network
kept lost separation twice in it where it had not without the trial world: once where a crew it pressed down came
down faster into a Heathrow arrival. Its lessons had all been recorded without the trial world.

`../pupil_64_trial.pt` (with `pupil_64_trial.teacher.json`): fitted from the network kept by `record_fit_and_fly.sh`,
four passes over its ordinary lessons (s6 alone, s7 aboard, s8 hard aboard) and two sets recorded in the decided world
(`teach --from-handover --pressed needed --departures --departure-control`): s30, the teacher alone on 100 hours of
any traffic (1,630 arrivals), and s31, the network kept aboard on 100 busy hours with disturbances (1,978 arrivals).
Its log is `fit_pupil_64_trial.log` (a first fit, cut off by a restart in its last
pass, was thrown away and the fit run again; the passes came out the same to the figure).

**On the 48 practice hours in the decided setup** (`practice48/`, `fly.sh`): the trial-world network, its pair for
landing rates and closures as the standard's, trying with the turns away from traffic, from handover, with
departures, the departure controller and the other traffic, in the trial world.

| 48 practice sessions, 753 arrivals | Losses of separation between arrivals / with a departure / with other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival | Departures held |
| --- | --- | --- | --- | --- | --- |
| The network kept, without the trial world (`../stage3/from_handover`) | 0 / 0 / 0 | 2 | 1 | 16.96 | 56 |
| The network kept, the decided setup (`../stage3/decided_setup_practice48`) | 1 / 0 / 1 | 0 | 3 | 16.74 | 44 |
| The trial-world network, the decided setup | 0 / 0 / 0 | 1 | 1 | 17.08 | 58 |

No loss of separation of any kind in the 48 practice hours, a go-around (session 25) and a pair inside the spacing
(session 24), a third of a minute an arrival slower than the network kept in the same setup. Not to replace the
network kept without the user's decision.
