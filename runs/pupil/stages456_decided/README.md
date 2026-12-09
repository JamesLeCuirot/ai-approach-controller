# The surprises in the setup decided on 8 December (9 December 2026)

The five surprises of stages 4 to 6, the eight busiest practice hours each, in the setup the user decided on for the
test hours: Gatwick's departures, the departure controller and the other traffic, the trial world, the network flying
every arrival from its handover, trying with the turns away from traffic. Flown for the network kept (with its pair
for landing rates and closures and the emergency look, as the standard) and for the trial-world network
(`../pupil_64_trial.pt`, a candidate, with the same pair). `fly.sh`; totals `python3 totals.py`; a line a session in
`eval.log`; `<who>_<arm>_<session>.csv`.

| Eight busiest hours, 202 arrivals each | Losses between arrivals | Losses with a departure | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Emergency, network kept | 0 | 0 | 0 | 2 | 17.93 |
| Emergency, trial-world network | 0 | 0 | 0 | 0 | 18.69 |
| Landing rate, network kept | 2 | 0 | 0 | 4 | 22.54 |
| Landing rate, trial-world network | 1 | 0 | 0 | 2 | 22.03 |
| Runway closed, network kept | 2 | 0 | 6 | 6 | 23.18 |
| Runway closed, trial-world network | 3 | 1 | 6 | 4 | 23.16 |
| Storms, network kept | 0 | 0 | 1 | 2 | 19.59 |
| Storms, trial-world network | 0 | 0 | 1 | 2 | 20.08 |
| Change of runway, network kept | 8 | 2 | 5 | 8 | 22.42 |
| Change of runway, trial-world network | 7 | 0 | 13 | 4 | 22.13 |
| **All five, network kept** | **12** | **2** | **12** | **22** | |
| **All five, trial-world network** | **11** | **1** | **20** | **12** | |

No loss of separation with the other traffic, and no aircraft into a storm cell, with either network. In a change of
runway the departures' wait and holds in the rows are those of the second part only (after the change); the losses
and the other counts are both parts'.

**The change of runway flown again.** In the first flights of it (`change_spoilt` in the scratchpad, not kept here)
the departures still to go at the change kept the climb-outs recorded for the old direction and climbed head-on into
the arrivals: 13 losses in session 6 for the network kept, 36 to 49 minutes an arrival. Fixed in acbc0ed (each is
turned round the middle of the runway, `pupil.turned_round`), and the change arm flown again from a worktree at that
commit. Only this run flew a change of runway with departures; every earlier one stands.

**A departure under a go-around** (`go_around_hold/`). Traced, the network kept's two losses with departures in its
session 6 with a change of runway were departures released while an arrival was going around over the runway (the
release rules looked only at arrivals short of the threshold). Now none is airborne within two minutes of a go-around
starting (50171b7). The two sessions with a loss with a departure flown again with it, from a worktree at that commit:

| Flown again | Losses between arrivals | Losses with a departure | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Change of runway, session 6, network kept (before) | 3 | 2 | 5 | 2 | 35.2 |
| Change of runway, session 6, network kept (after) | 3 | 0 | 3 | 2 | 26.0 |
| Runway closed, session 17, trial-world network (before) | 1 | 1 | 1 | 0 | 27.5 |
| Runway closed, session 17, trial-world network (after) | 2 | 1 | 3 | 0 | 27.8 |

The loss with a departure left in session 17 is the AI's: an arrival climbed to FL80 over a departure and brought back
down to FL70 above it two minutes later, while the departure was level at 6,200 ft on its real climb-out (2.4 NM and
840 ft). The tables above are as first flown; the other sessions with go-arounds were not flown again.
