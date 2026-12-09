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
