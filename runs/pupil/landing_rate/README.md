# A lower landing rate for a spell (stage 5): how the network of today copes

Flown on 6 December 2026 from the branch `wip/landing-rate` by the network kept, trying before it speaks, with nothing taught for it. The session option `--rate FROM_MIN TO_MIN NM` asks for that spacing between every pair on the final approach for that spell (low visibility, a strong wind, departures to fit in); the controllers are told ten minutes before it begins. The planner and the safety check space by the rate told, and the network is shown each gap behind the aircraft ahead smaller by what the rate asks beyond the radar minimum, so that room to spare means room beyond the rate.

`bash runs/pupil/landing_rate/fly.sh <arm> <sessions...>` flies them, one practice session at a time (seed 2028; the eight busiest of the 48).

| Eight busy practice sessions, 202 arrivals | Landed | Losses of separation | Go-arounds | Pairs inside the spacing asked | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Nothing happening (rows of `../practice_33_network_taught_on_with_hard_hours_trying.csv`) | 202 | 0 | 3 | 3 | 18.13 |
| 6 NM from minute 10 to minute 40 (`session_<n>_six_10_40.csv`) | 202 | 1 | 3 | 8 | 21.35 |

By session (losses of separation / go-arounds / pairs inside the spacing asked, minutes per arrival):

| Session | Runway | Arrivals | Nothing happening | 6 NM for half an hour |
| --- | --- | --- | --- | --- |
| 6 | 26L | 28 | 0 / 0 / 1, 21.2 | 0 / 0 / 1, 29.5 |
| 7 | 26L | 27 | 0 / 0 / 1, 16.5 | 0 / 0 / 1, 16.6 |
| 10 | 26L | 23 | 0 / 2 / 0, 18.3 | 0 / 1 / 0, 19.1 |
| 17 | 08R | 30 | 0 / 1 / 1, 19.8 | 0 / 1 / 3, 23.0 |
| 20 | 26L | 23 | 0 / 0 / 0, 16.4 | 0 / 0 / 2, 19.1 |
| 24 | 08R | 21 | 0 / 0 / 0, 18.3 | 0 / 1 / 0, 20.1 |
| 28 | 26L | 23 | 0 / 0 / 0, 15.9 | 0 / 0 / 0, 16.3 |
| 35 | 26L | 27 | 0 / 0 / 0, 17.8 | 1 / 0 / 1, 24.9 |

What it shows. Every arrival landed. The spacing asked was kept by all but eight pairs, at three minutes an arrival more (the half-hour takes some eight landings fewer than the traffic brings, and they wait in the stacks). One loss of separation in the eight sessions, in session 35, which has none without the rate: the waiting is done in the stacks, where the network is weakest (the hard hours). The stage's gate asks for the spacing kept with no loss of separation, so this is short of it by that loss and by the eight pairs.

`session_0_as_it_stands.csv` is the check that with no rate the branch flies as the record does (row 0 of `practice_33`, to the figure). `fly_safeguards.sh` (the same spell with the safety check's margin and trying's catch-up) was written and not flown: the machine was given to teaching the scenarios instead.
