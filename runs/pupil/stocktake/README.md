# Stocktake of the surprises in the current standard (11 December 2026)

The four surprises other than the change of runway, eight busiest practice sessions each (35, 17, 6, 7, 10, 20, 28,
24), in the standard of 10 December: the trial-world network trying with the pair outside changes and emergencies,
Gatwick's departures, the departure controller, the other traffic, turns away from traffic, the trial world, from
handover, and the stall guard at 5 minutes (`fly.sh`, from 68a8c9c; `flown/`). Against the same surprises flown on 9
December before the stall guard and the departures' hold after a go-around (`../stages456_decided/trial_*`).

| Eight busiest hours | Losses of separation | With departures | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| An emergency | 0 | 0 | 0 | 0 | 18.69 |
| A lower landing rate | 1 | 0 | 0 | 2 | 22.25 |
| A closed runway | 4 | 1 | 8 | 1 | 23.21 |
| Storms (no aircraft into a cell) | 0 | 0 | 1 | 2 | 20.08 |
| A change of runway, with the cutoff and the climb-out check (`../change_carry`) | 4 | 0 | 4 | 3 | 22.46 |

The emergency, the landing rate and the storms came out as on 9 December, hour for hour (the landing rate 0.2
minutes an arrival slower). The closed runway did not: 4 losses and 8 go-arounds against 3 and 6, with 1 pair inside
the spacing against 4. Five of its hours were the same; the departures' hold after a go-around changes when the
departures go, and three hours went their own ways from there.

The closed runway is the weakest. Its losses, traced (`trace_closed.sh`, `traced/`), are of the ordinary kinds, none
at the closure itself: in session 6 an aircraft climbed at about 1,000 ft/min into one level at 7,000 ft eight
seconds before the runway closed (2.9 NM and 77 ft); in session 35 an aircraft descending slowly at 7,600 ft passed one
holding at TIMBA at 7,000 ft (2.8 NM and 547 ft) two minutes before it closed; in session 17 a departure stopped at
6,200 ft under an arrival at 7,000 ft eighteen minutes in, and, late in the hour, one aircraft climbing away from a
go-around and one descending (2.7 NM and 869 ft).
