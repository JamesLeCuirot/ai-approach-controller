# The whole arrangement on the busiest hours (stages 4 to 6)

Flown on 7 December 2026 from the branch `wip/stack-order`. Each file is one of the eight busiest practice sessions (seed 2028: sessions 35, 17, 6, 7, 10, 20, 28 and 24, 202 arrivals), flown trying before it speaks (`fly --trying 2`), with one surprise: `<tag>_session_<n>_<arm>.csv`, where the arm is

| Arm | The surprise (`fly` options) |
| --- | --- |
| `practice` | none |
| `emergency` | an aircraft declares an emergency at minute 20, the last in the queue but one (`--emergency 20 0.9`) |
| `rate` | 6 NM between every pair on the final approach from minute 10 to minute 40 (`--rate 10 40 6`) |
| `closed` | the runway closed from minute 20 to minute 30 (`--closed 20 30`) |
| `storms` | two storm cells, crews steering round them (`--storms 2 --crews-avoid`) |
| `change` | the runway in use changed at minute 25 (`--change 25`) |

## The arrangement (`arr_…`, `fly_arrangement.sh`)

The network kept (`fly --model kept`, `runs/pupil/pupil_32_hard_hours.pt`), trying before it speaks, with:

- the look for an emergency (`--weigh-emergency 1`);
- the fifth taught network answering only while a landing rate or a closure is told (`--surprise-model`, with `--surprise-not-for-emergencies --surprise-not-for-changes`; checked: `arr_session_10_closed.csv` is the pair's flight of that hour to the figure). That network is `../pupil_54_surprises_no_weather.pt` (fitted by `../teaching_round_3/fit5.sh`; a candidate, not the network kept);
- no level rule or stack-order rule in the safety check.

Where the arrangement flies an arm exactly as a flight already on record, that flight stands for it:

| Arm | Flights | Landed | Losses of separation | Go-arounds | Pairs inside the spacing | Minutes per arrival | And |
| --- | --- | --- | --- | --- | --- | --- | --- |
| None | rows of `../practice_33_network_taught_on_with_hard_hours_trying.csv` (`arr_session_17_practice.csv` flown again: the same to the figure) | 202 | 0 | 3 | 3 | 18.13 | |
| Emergency | the network kept with the look (`kept_look_session_<n>_emergency.csv`, here) | 202 | 0 | 2 | 2 | 18.17 | 15.96 minutes from declaring to landing (16.85 without the look); passed by an aircraft with further to fly once |
| Landing rate | the pair (`pair_session_<n>_rate.csv`, here) | 202 | 0 | 0 | 2 | 22.24 | |
| Runway closed | the pair (`pair_session_<n>_closed.csv`, here) | 202 | 1 | 5 | 3 | 23.42 | 2 went around at the closed runway |
| Storm cells | `whole2_session_<n>_storms.csv` (the network kept answers: weather is no surprise for the pair) | 202 | 2 | 3 | 0 | 19.76 | no aircraft into a cell |
| Change of runway | `arr_session_<n>_change.csv` | 202 | 3 | 10 | 6 | 21.24 | 12 minutes with no landing at the change, on average; 1 went around at the old runway |

## On the way there

- `whole_…` (`whole.sh`): the first run, with one level to one aircraft in a stack (`APPROACH_STACK_LEVELS=1`) and the pair answering through emergencies. Stopped after ten flights: three losses of separation in session 17 (landing rate and closure), each about levels at a stack.
- `left_…` (`fly_level_rule.sh`, `LEVELS=left`) and `free_…` (`fly_free.sh`, `LEVELS=free`): the level rule tightened two ways, on the two fullest sessions. Each stopped the losses it was written for, and the flight had another; `left` was two to three minutes an arrival slower.
- `whole2_…` (`run.sh`, `fly_free.sh` with `LEVELS=none`): the second run, with no level rule. Its emergency flights (35, 17, 6) had the pair answering through the emergency, which in session 6 told two aircraft of one stack to swap levels (a loss of separation, and 24.9 minutes an arrival against 21.6); its change flight (35) hid the change from the networks (`--change-unseen`), which made the network kept worse (2 losses of separation and 7 go-arounds against none and 2). Both led to the two options above. Its storm flights are the arrangement's.

`trace_loss.py <flight.npz>` finds each loss of separation in a flight and follows the two aircraft back three or four minutes; `reasons.py` counts why the safety check refused what it refused. The plan has what it all means: [the whole arrangement](../../../docs/project-plan.md).
