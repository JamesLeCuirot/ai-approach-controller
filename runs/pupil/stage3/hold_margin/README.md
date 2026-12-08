# Stage 3: held departures costed, and a margin round traffic, in trying (8 December 2026)

The network kept, trying before it speaks, with departures, the departure controller and the other traffic, on the
eight busiest practice sessions (35, 17, 6, 7, 10, 20, 28, 24), with one of two options (`fly.sh`, from
`wip/stack-order` at e90e622; both off unless asked for):

- `hold_session_<n>.csv`: `--hold-weight 0.5`. In a copy, a departure stopped below its climb costs 0.5 a minute (a
  go-around costs 3), and an arrival a departure is stopped for over 30 s is trouble, tried on changes as one losing
  separation would be.
- `margin_session_<n>.csv` (and sessions 15 and 41, the two with losses of separation with the other traffic):
  `--traffic-margin --traffic-turns`. In a copy, an arrival within half a mile and 300 ft of a loss of separation with
  a departure or the other traffic, closing, counts as one; and such an aircraft is tried on turns away.

| Eight busiest sessions | Losses of separation | Go-arounds | Pairs inside the spacing | Minutes per arrival | Departures' wait | Departures held |
| --- | --- | --- | --- | --- | --- | --- |
| The network kept (`../kept_trying_departures_control_others_<n>.csv`) | 0 | 1 | 3 | 18.30 | 2.93 | 10, 28.8 minutes |
| With the turns (`../traffic_turns`) | 0 | 1 | 4 | 18.24 | 2.93 | 11, 32.7 minutes |
| Held departures costed | 0 | 2 | 1 | 18.23 | 2.75 | 8, 30.3 minutes |
| The traffic margin and the turns | 0 | 1 | 2 | 18.54 | 2.86 | 7, 23.7 minutes |

(Departures' wait: the mean of the sessions' means, in minutes beyond when they really took off.)

Neither is a gain. Costing held departures held fewer of them, for as many minutes: an arrival already at 6,000 to
7,000 ft over the departures' way is not cleared by stopping its descent, which is what trying tries. The margin
held fewer for fewer minutes, at a quarter of a minute an arrival. On sessions 15 and 41 it did what the turns
alone did (15's loss with the other traffic gone; 41's left, which came before the network was flying: see the
plan). Both stay off.
