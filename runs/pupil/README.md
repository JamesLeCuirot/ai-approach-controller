# The trained network (the pupil): practice flights and the saved network

Each `practice_*.csv` is a pupil flying the 48 practice sessions alone (seed 2028's first 48 training-hour sessions,
753 arrivals; never learnt from), one row a session, scored as the planner alone is. The story is in the
[project plan](../../docs/project-plan.md#the-first-trained-network-29-november); the code is
[`approach/ai/pupil.py`](../../approach/ai/pupil.py).

| File | Pupil | Landed | Losses of separation | Go-arounds | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| `practice_01_first_copy.csv` | First copy: 100 teacher hours | 747 | 248 | 242 | 20.22 |
| `practice_02_order_cues.csv` | With the order cues | 741 | 256 | 119 | 19.51 |
| `practice_03_disturbed_teacher_hours.csv` | With 100 disturbed teacher hours as well | 751 | 168 | 103 | 18.96 |
| `practice_04_pupil_aboard_stack_cues.csv` | With 60 more, the pupil aboard, and the stack cues | 752 | 102 | 76 | 18.26 |
| `practice_05_spacing_cues.csv` | With 60 more again, and the spacing cues | 753 | 113 | 59 | 17.94 |
| `practice_06_one_at_a_time.csv` | The same 320 hours, speaking to one aircraft at a time, with the stack levels as given out | 747 | 82 | 73 | 17.99 |
| `practice_06_one_at_a_time_steady2.csv` | The same pupil, leaving a standing instruction alone until the new one is twice as likely | 751 | 59 | 48 | 17.86 |
| `practice_06_one_at_a_time_steady3.csv` | Three times as likely | 751 | 60 | 44 | 17.72 |
| `practice_06_one_at_a_time_steady5.csv` | Five times as likely | 738 | 184 | 63 | 18.82 |
| `practice_07_busy_hours_go_arounds.csv` | With 60 busy hours more, go-arounds called for practice (twice as likely, as all below) | 752 | 61 | 50 | 17.76 |
| `practice_07_busy_hours_go_arounds_slower_at_once.csv` | The same pupil, a slower speed given at once | 753 | 62 | 43 | 17.62 |
| `practice_07_busy_hours_go_arounds_caution0.5.csv` | The same pupil (before a slower speed was given at once), shown each gap 0.5 NM smaller | 752 | 62 | 45 | 17.76 |
| `practice_07_busy_hours_go_arounds_caution1.0.csv` | Shown each gap 1.0 NM smaller | 752 | 61 | 46 | 18.07 |
| `practice_08_practice_round_1.csv` | After one round of practice against the scores: the `practice_07` pupil learning from the best of four of its own flights of 48 training hours | 752 | 43 | 34 | 17.44 |
| `practice_09_practice_round_2.csv` | After a second round, practised the same way from the `practice_08` pupil | 752 | 62 | 38 | 17.39 |
| `practice_10_trying_before_speaking.csv` | The `practice_08` pupil trying before it speaks (`fly --trying 2`): its flight flown on in a copy of the simulator every 30 seconds, and small changes tried where the copy shows a loss of separation or a go-around | 752 | 2 | 8 | 17.24 |
| `practice_12_trying_close_gaps_too.csv` | The `practice_08` pupil trying before it speaks, with a landing gap inside the minimum as trouble too (`fly --trying 2 --gaps`), and aircraft taken out of the radar manoeuvring area counted against a change: 12 gaps inside the minimum against 49, 15 go-arounds against 8 | 752 | 1 | 15 | 17.28 |
| `practice_11_learnt_from_trying_flights.csv` | The `practice_08` pupil after learning on from 48 busy training hours it flew trying before it spoke, flown alone again: no better | 751 | 56 | 34 | 17.41 |
| `practice_13_tried_answers_counting_100_times.csv` | The `practice_08` pupil after learning on from 48 more busy training hours it flew trying before it spoke, the answers changed after trying counting 100 times as much as the rest (`fit --held-weight 100`), flown alone again: no better beyond chance | 753 | 46 | 27 | 17.27 |
| `practice_14_taught_the_turn_in_for_wind.csv` | The `practice_08` pupil after learning on from the same recordings with each turn-in heading put as the planner gives it when it allows for the wind (30 November): flown alone, worse | 752 | 53 | 56 | 17.89 |
| `practice_15_as_it_is.csv` | The `practice_08` pupil alone again, through `python -m approach.ai.pupil fly` as it is now: the like-for-like row for the next | 752 | 45 | 35 | 17.49 |
| `practice_15_turn_in_for_wind_as_said.csv` | The same pupil with its turn-in heading turned into the heading that makes that track in the wind as it is said (`fly --turn-in track`): no better here, worse on the hours kept aside | 753 | 51 | 33 | 17.48 |
| `practice_16_trying_turn_ins_for_any_trouble.csv` | The `practice_08` pupil trying before it speaks, with other turn-in headings tried for an aircraft in any trouble (as first built, 30 November) and the look for an idle runway: quicker, but 5 losses of separation against the 2 of `practice_10` | 752 | 5 | 6 | 17.02 |
| `practice_17_trying_turn_ins_for_go_arounds_and_idle_runway.csv` | The `practice_08` pupil trying before it speaks, with other turn-in headings tried only for an aircraft a copy shows going around (`--turn-ins`) and the look for an idle runway (`--idle`), in the same two halves as `practice_10`: no different beyond chance (5 go-arounds against 8, one more loss of separation), so both stay off. Tracing its one extra loss of separation found two faults in the turn-in headings, since put right | 753 | 3 | 5 | 17.16 |
| `practice_18_trying_idle_turn_ins_and_close_gaps.csv` | The `practice_08` pupil trying before it speaks with everything of 30 November on (`--idle --turn-ins --gaps`, commit 3207a75: what a copy cannot see past its end is no longer a gain), in the same two halves as `practice_10`: 7 gaps inside the minimum against 49 and 4 go-arounds against 8, but 4 losses of separation against 2 (within chance) and the busiest session 5.6 minutes per arrival slower. The first flight with approaches broken off counted (`approaches_broken_off`): 4 | 752 | 4 | 4 | 17.43 |
| `practice_19_trying_as_on_29_november_on_todays_code.csv` | The `practice_08` pupil trying before it speaks on today's code with the three options of 30 November off (`fly --trying 2 --no-idle --no-turn-ins --no-gaps`), in the same two halves: the like-for-like row for `practice_18` (`practice_10` was flown a few hours before an aircraft taken out of the radar manoeuvring area counted against a change), and the first flight of plain trying with approaches broken off counted (4). It comes out as `practice_10` did | 752 | 2 | 9 | 17.18 |
| `practice_20_todays_network_where_crews_fly_as_real_ones.csv` | The `practice_08` pupil alone where the simulated crews come down and slow down as real ones do (`fly --descents by_speed --slowing needed`, 1 December), nothing else changed: the like-for-like row is `practice_15_as_it_is` (45 losses of separation, 35 go-arounds, 17.49) | 752 | 61 | 48 | 17.95 |
| `practice_21_trying_with_the_minutes_still_to_fly_counted.csv` | The `practice_08` pupil trying before it speaks with the 30 November options on and the minutes the aircraft still have to fly when a copy ends counted against a change (`fly --trying 2`, as it is from 1 December; `--to-go`), in the same two halves as `practice_18`: the same 4 losses of separation, 3 go-arounds against 4, 5 gaps inside the minimum against 7, 4 approaches broken off, and 0.41 minutes per arrival quicker (beyond chance); the busiest session 23.1 minutes per arrival against 30.7 | 752 | 4 | 3 | 17.02 |
| `practice_22_todays_network_trying_where_crews_fly_as_real_ones.csv` | The `practice_08` pupil trying before it speaks, as trying is from 1 December, where the simulated crews come down and slow down as real ones do (`fly --trying 2 --descents by_speed --slowing needed`): beside `practice_21` in today's world, the same 4 losses of separation, 4 go-arounds against 3, 6 gaps inside the minimum against 5, 8 approaches broken off against 4, and 0.19 minutes per arrival slower | 751 | 4 | 4 | 17.20 |
| `practice_23_realistic_world_network_first_fit.csv` | A second network, taught where crews come down and slow down as real ones do, from the planner with its direct routes (`teach`/`fly --planner ... --descents by_speed --slowing needed`), flown alone there: the first fit, on 100 teacher hours, 100 disturbed and 60 + 60 with the `practice_08` pupil aboard | 753 | 76 | 61 | 17.94 |
| `practice_24_realistic_world_network_with_itself_aboard.csv` | The same, fitted on with 60 busy hours with go-arounds called for practice and 60 more, the first fit aboard (`pupil_24_realistic_world_direct_routes.pt`): beside the `practice_08` pupil alone in that world (`practice_20`), 22 fewer go-arounds and 0.69 minutes per arrival quicker (both beyond chance), 10 fewer losses of separation (within chance) | 753 | 51 | 26 | 17.25 |
| `practice_25_realistic_world_network_practice_round.csv` | The same after a round of practice against the scores (the best of four of its own flights of 48 busy training hours): no better, so the network of `practice_24` is the one kept | 753 | 50 | 34 | 17.42 |
| `practice_26_realistic_world_network_trying.csv` | The network of `practice_24` trying before it speaks, as trying is from 1 December, in its own world (`fly --trying 2 --planner runs/pupil/planner_with_direct_routes.json --descents by_speed --slowing needed`): beside the `practice_08` pupil trying there (`practice_22`), 0.47 minutes per arrival quicker and 6 fewer gaps inside the minimum (both beyond chance), every arrival landed and no approach broken off (8), with 2 more losses of separation and 3 more go-arounds (within chance) | 753 | 6 | 7 | 16.73 |
| `practice_27_trying_with_a_margin_in_the_copies.csv` | The `practice_08` pupil trying before it speaks in the standard world, a pair that comes within half a mile of a loss of separation in a copy counted as one (`fly --trying 2 --margin 0.5`): beside `practice_22`, 3 losses of separation against 4 and 1 gap inside the minimum against 6 (within chance), but 12 go-arounds against 4 (beyond chance) and a quarter of a minute per arrival slower. Not adopted: the margin stays off | 752 | 3 | 12 | 17.45 |
| `practice_28_realistic_world_network_trying_with_level_holds.csv` | The network of `practice_24` trying before it speaks as in `practice_26`, with level holds among the things tried (`fly --trying 2 --level-holds`: for an aircraft a copy shows in a loss of separation, its descent stopped for two minutes at the thousand feet below or above where it is): beside `practice_26`, 2 losses of separation against 6 (within chance), 3 go-arounds against 7 (beyond chance), 1 gap inside the minimum against none, the same minutes per arrival, and 44 of the 48 sessions with neither a loss nor a go-around against 39 | 753 | 2 | 3 | 16.73 |
| `practice_29_todays_network_trying_with_level_holds.csv` | The `practice_08` pupil trying before it speaks in the standard world, with level holds among the things tried (`fly --trying 2 --level-holds`): beside `practice_22`, 2 losses of separation against 4, 752 landed against 751 and 5 approaches broken off against 8, with 6 go-arounds against 4 and 7 gaps inside the minimum against 6 (every difference within chance), 0.07 minutes per arrival quicker. A trade-off by the rule for a change, so it was put to the user, who switched level holds on (2 December) | 752 | 2 | 6 | 17.13 |
| `practice_30_todays_network_trying_with_level_holds_and_a_second_change.csv` | The `practice_08` pupil trying before it speaks in the standard world, with level holds and with `--second-change` (`fly --trying 2 --level-holds --second-change`: changes tried for the aircraft in trouble in any copy, and a second change at a look for trouble the first leaves alone; the rows count the second changes): beside `practice_29`, the same 2 losses of separation, 5 go-arounds against 6, 3 gaps inside the minimum against 7 (beyond chance) and 0.19 minutes per arrival slower (within chance); beside `practice_22` (trying as it is), 2 losses of separation against 4, 3 gaps against 6, 5 approaches broken off against 8, with 5 go-arounds against 4 and 0.12 minutes per arrival slower (all within chance). The second change stays off (level holds are on from 2 December) | 752 | 2 | 5 | 17.33 |
| `practice_31_realistic_world_network_trying_with_level_holds_and_a_second_change.csv` | The network of `practice_24` trying before it speaks with level holds and `--second-change`, as `practice_30`: beside `practice_28` (level holds alone), 1 loss of separation against 2 and no gap inside the minimum against 1, with 5 go-arounds against 3 and 0.08 minutes per arrival slower (all within chance; 39 of the 48 sessions flown exactly as before, 13 second changes in all). Beside `practice_26` (trying as it is): 1 loss of separation against 6 (beyond chance), 5 go-arounds against 7. The second change is about even for both networks, and stays off | 753 | 1 | 5 | 16.82 |
| `practice_32_network_taught_on_with_hard_hours.csv` | The network of `practice_24` taught on (`fit --start`, 8 passes) with recordings from hours harder than any real one (`teach --hard 30 44 --busy 13`: 150 of the teacher alone, 100 with the network aboard making its own slips; the teacher alone has 255 to 379 losses of separation in each 50 of them) beside what it had (`pupil_32_hard_hours.pt`), flown alone: beside `practice_24`, 44 losses of separation against 51, 19 go-arounds against 26, 45 gaps inside the minimum against 49 and 0.28 minutes per arrival quicker (0.03 slower to 0.62 quicker), each within chance; quicker in 25 sessions and slower in 15 | 753 | 44 | 19 | 16.97 |
| `practice_33_network_taught_on_with_hard_hours_trying.csv` | The same network trying before it speaks, level holds on (`fly --trying 2`), like for like with `practice_28`: no losses of separation against 2 (none to 5 fewer), 7 go-arounds against 3 (10 more to 1 fewer), 3 gaps inside the minimum against 1, the same minutes per arrival; every arrival landed in both. The first flight of the 48 practice sessions by a trained network with no loss of separation | 753 | 0 | 7 | 16.71 |
| `practice_34_network_taught_from_real_hours_alone.csv` | A network taught from nothing on 507 real sessions recorded in the teacher's form (`approach.ai.real_recording`: what the real controllers had each aircraft doing, read from what its crew selected and flew; 887,040 aircraft-steps), flown alone: it cannot fly alone. A third of the arrivals landed; 44% of its aircraft-steps were spent holding (3% for the network of `practice_32`), and its cleared aircraft were on the localiser 6% of the time (82%). In the real hours every cleared aircraft went on to land, so it never saw one going astray | 255 | 703 | 767 | 53.0 |
| `practice_35_network_taught_on_with_real_hours.csv` | The network of `practice_32` taught on (5 passes) with 252 of those real sessions beside part of what it had (the teacher alone, the recordings with a network aboard, part of the hard hours; real hours 38% of the steps), flown alone: beside `practice_32`, 49 losses of separation against 44, 31 go-arounds against 19 (17 against 4 on 08R), 57 gaps inside the minimum against 45, 2 arrivals not landed, 0.24 minutes per arrival slower, each within chance; what it tells aircraft, and how often, is unchanged. No gain from the real hours mixed in this way | 751 | 49 | 31 | 17.21 |
| `practice_36_second_hard_hours_pass.csv` | The network of `practice_32` taught on again with 100 more hard hours recorded with it aboard (not kept in the repository), flown alone: 39 losses of separation against 44, 17 go-arounds against 19, within chance; on the wider measure below it is level with `practice_32` | 753 | 39 | 17 | 16.88 |
| `practice_37_second_hard_hours_pass_trying.csv` | The same network trying before it speaks, level holds on, like for like with `practice_28` and `practice_33`: 3 losses of separation, 5 go-arounds, 4 gaps inside the minimum: within chance of both | 753 | 3 | 5 | 16.67 |
| `practice_38_third_hard_hours_pass.csv` | A third pass, its hard hours drawn from the 30 days added on 3 December too (not kept in the repository), flown alone: no gain on the second (42 losses of separation, 16 go-arounds) | 753 | 42 | 16 | 16.97 |
| `practice_39_judge_network_trying.csv` | The network with the judge of trouble ahead (`pupil_39`) trying before it speaks, a look every 30 s as ever: 1 loss of separation, 6 go-arounds, 4 gaps inside the minimum; 14,451 copies flown | 753 | 1 | 6 | 16.82 |
| `practice_40_judge_network_trying_paced_by_its_judge.csv` | The same flights with trying paced by the judge (`--judge 0.022 0.15`: no look while it marks no aircraft, a look as soon as 10 s after the last where it marks one): no loss of separation, 5 go-arounds, 1 gap inside the minimum, all within chance of `practice_39`; 21,239 copies flown, 47% more | 753 | 0 | 5 | 16.76 |
| `practice_42_network_kept_trying_with_sifting.csv` | The network kept from 4 December (`pupil_32`) trying before it speaks with sifting (`--sift`: each change tried with the first set of crews alone, the other set flown only for the six that helped most there), like for like with `practice_33`: the same in 45 of the 48 sessions; one go-around more and 1.2 minutes per arrival slower in the busiest (28 arrivals); 11,328 copies flown against 13,437 | 753 | 0 | 8 | 16.76 |
| `practice_43_network_kept_trying_with_the_look_for_time.csv` | The network kept from 4 December trying before it speaks with the look for time (`--quicker`, 8662bf9: where a look shows no trouble, an aircraft 20 NM or more out that the network is slowing by 20 kt or more is tried left at its speed for three minutes, in copies flown ten minutes, and is if every copy is free of trouble and quicker), like for like with `practice_33`: 0.19 minutes per arrival quicker (0.08 to 0.31, beyond chance), quicker in 27 sessions and slower in 6; 6 go-arounds against 7 and 4 gaps inside the minimum against 3, both within chance; 136 changes for time made; 16,391 copies flown against 13,437 | 753 | 0 | 6 | 16.52 |
| `practice_06_and_07_together.csv` | The pupils of rows 06 and 07 answering together (each answer the average of theirs) | 737 | 86 | 41 | 18.22 |

The planner alone (the teacher) on the same sessions: 753 landed, 29 losses of separation, 14 go-arounds, 17.25
minutes per arrival.

The real controllers on the same 48 sessions, scored by the same code (`practice_48_real_controllers.csv`, from
`approach.ai.evaluate.real_rows`; 4 December): 753 landed, no losses of separation, 3 go-arounds, 17.69 minutes per
arrival. A loss of separation counted for them is the scoring's count, not a finding that a rule was broken. Session
by session the network kept, trying (`practice_33`), is quicker than they were in 21 of the 48 and a tenth of a
minute per arrival slower in the middle one (level on 26L, 0.7 slower on 08R); with the look for time
(`practice_43`) it is quicker in 26 and a tenth of a minute quicker in the middle one (0.1 quicker on 26L, 0.2
slower on 08R). As on the test, the average flatters the network: the real controllers' slowest hours here took
22 to 28 minutes per arrival.

The planner alone as it stands on 1 December (with the rule of 29 November against turning an aircraft in where it
would have to reverse, which the flight above was flown before), one row a session, flown by the look-ahead's code
(`approach.ai.lookahead.fly_session` with no look-ahead):
**A wider measure for networks flying alone** (3 December). On the 48 practice sessions two networks flying alone have to differ by twenty-odd losses of separation before the difference is beyond chance. `wide_192_more_practice_sessions_<network>.csv` are 192 more sessions drawn as the practice sessions are (`fly --sessions 240 --part 48 240`: seed 2028, sessions 48 to 239; nothing is ever learnt from that seed), flown alone by the network kept and by the three hard-hours passes. With the first 48 that is 240 sessions and 3,883 arrivals each:

| Alone, 240 sessions | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| The network kept until 4 December (`pupil_24`) | 3,881 | 300 | 167 | 311 | 17.24 |
| First hard-hours pass (`pupil_32`), the network kept from 4 December | 3,882 | 209 | 120 | 278 | 16.97 |
| Second pass | 3,881 | 230 | 136 | 308 | 17.01 |
| Third pass | 3,883 | 223 | 114 | 299 | 16.92 |

The first pass against the network kept: 91 fewer losses of separation (36 to 150), 47 fewer go-arounds (12 to 81), 0.28 minutes per arrival quicker (0.11 to 0.45), all beyond chance. The three passes are within chance of one another.

`pupil_39_judge_of_trouble_ahead.pt` (3 December) is the first pass taught on with the second pass's lessons and, beside its answers, a judge of trouble ahead (`fit --risk-weight 1`: for each aircraft, whether it is in a loss of separation or going around in the next five minutes, told from how each recording went on). Alone on the 240 sessions (`wide_240_practice_sessions_judge_of_trouble_ahead.csv`): 3,883 landed, 211 losses of separation, 111 go-arounds, 304 gaps inside the minimum, 16.89 minutes per arrival: level with the first pass, and beside the second pass (the same lessons without the judge) 19 fewer losses of separation, 25 fewer go-arounds and 0.13 minutes quicker, none beyond chance. The judge itself, on hours it has not learnt from: of a look that finds trouble and one that does not, it scores the first higher 88% of the time on real hours and 82% on hard ones; looking only where it says 0.022 or more would keep 99% of the looks that find trouble on real hours and skip half of all looks.

**Hard hours with trying** (4 December). Twelve hard hours (`fly --trying 2 --seed 7201 --first 2 --busy 13 --hard 26 36`, sessions 0 to 11: 402 arrivals, 23 to 40 an hour), learnt from by none of the networks flown on them:

| With trying, 12 hard hours | File | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | Copies flown |
| --- | --- | --- | --- | --- | --- | --- | --- |
| The network kept until 4 December (`pupil_24`), a look every 30 s | `hard_hours_12_kept_network_trying.csv` | 402 | 16 | 4 | 12 | 21.43 | 27,039 |
| The first hard-hours pass (`pupil_32`), a look every 30 s | `hard_hours_12_first_hard_hours_pass_trying.csv` | 402 | 1 | 3 | 10 | 20.25 | 16,064 |
| The judge network (`pupil_39`), a look every 30 s | `hard_hours_12_judge_network_trying.csv` | 395 | 0 | 1 | 11 | 20.70 | 17,678 |
| The judge network, paced by its judge (`--judge 0.022 0.15`) | `hard_hours_12_judge_network_trying_paced_by_its_judge.csv` | 402 | 6 | 1 | 2 | 21.01 | 43,652 |
| The first hard-hours pass, sifted (`--sift`, 4 December) | `hard_hours_12_network_kept_trying_with_sifting.csv` | 402 | 1 | 2 | 9 | 20.20 | 11,120 |
| The first hard-hours pass again, nothing changed but the draws (`--try 1`, 5 December) | `hard_hours_12_network_kept_trying_other_draws.csv` | 402 | 3 | 1 | 14 | 20.04 | 17,451 |
| The first hard-hours pass with the look for time as it was until 5 December (`--quicker`, 8662bf9) | `hard_hours_12_network_kept_trying_with_the_look_for_time.csv` | 402 | 7 | 4 | 13 | 20.33 | 20,254 |

**What chance alone does on these hours** (5 December). The same twelve hours flown by the same network with nothing changed but the draws (its own flight's and the copies' crews) came out with 3 losses of separation where the first flight had 1, 1 go-around against 3, 14 gaps inside the minimum against 10, and 20.04 minutes per arrival against 20.25; hour by hour the minutes differ by 1.2 (standard deviation). So on these hours one to three losses of separation is what the network kept does, and a change has to be set beside both flights. The look for time as it was (no trouble with two sets of crews, and quicker) had 7, four of them in one hour, and gained no time: more than either flight as it stands. From 5 December a change for time must also show no trouble with two more sets of crews.

The first hard-hours pass against the network kept: 15 losses of separation fewer (none to 34) and 1.2 minutes per arrival quicker (0.3 to 2.0, beyond chance), every arrival landed. The judge network against the network kept: 16 losses of separation fewer (1 to 35), beyond chance; one hour of 37 arrivals where it landed 30. The two are within chance of each other. Paced by its judge: 9 close gaps fewer (4 to 14), beyond chance, and 6 losses of separation more (none to 17), five of them in that one hour, for two and a half times the copies: the pacing stays off.

**A round of its own flying, and every change tried in it** (3 December). Round 1 is the network kept, trying before it speaks, on hard hours (`fly --trying --hard 26 36`, with every look and every change tried kept beside the steps). `python -m approach.ai.pupil tried` makes a round ready and `fit --tried` teaches every change tried in it beside the marks ([the plan](../../docs/project-plan.md) has the method). Each network below is the first hard-hours pass taught on with the judge network's lessons and the round; none is kept in the repository.

| Alone, 240 sessions | File | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| The round's steps taught from the teacher's marks, with the tries (a mistake: in a flight the network flies itself those marks are the teacher's own plan's) | `wide_240_practice_sessions_round_1_from_the_teachers_marks.csv` | 3,777 | 647 | 490 | 258 | 20.58 |
| The round as flown (16 flights) | `wide_240_practice_sessions_round_1_as_flown.csv` | 3,881 | 218 | 118 | 282 | 16.88 |
| The round as flown and every change tried (3,584 of them) | `wide_240_practice_sessions_round_1_with_every_change_tried.csv` | 3,881 | 205 | 123 | 299 | 16.94 |

The last two are within chance of the judge network (211, 111, 304, 16.89) and of each other on everything: at this size a round teaches nothing that can be measured.


| File | World and planner | Landed | Losses of separation (at the stacks) | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| `planner_alone_todays_world.csv` | Today's world, the standard planner | 753 | 20 (5) | 7 | 18 | 17.34 |
| `planner_alone_where_crews_fly_as_real_ones.csv` | Crews that come down and slow down as real ones do (`descents="by_speed"`, `slowing="needed"`), the standard planner | 753 | 24 (6) | 10 | 19 | 17.30 |
| `planner_alone_with_direct_routes_where_crews_fly_as_real_ones.csv` | The same world, the planner with its direct routes (`straight_reach="wide"`, `inbound_speed="own"`) | 753 | 33 (13) | 9 | 31 | 17.04 |

`test120_07_busy_hours_go_arounds_slower_at_once.csv`: the pupil of the `practice_07` rows flown once, alone, on the
120 test sessions (seed 2026, test hours; 1,785 arrivals), to report: 1,780 landed, 172 losses of separation, 99
go-arounds, 17.68 minutes per arrival. Nothing about the pupil was chosen on those hours and nothing is learnt from
them.

`pupil_32_hard_hours.pt` is the first hard-hours pass (the `practice_32` row) and from 4 December 2026 the network kept (the user's decision): `fly --model kept` flies it, with the same teacher as the network it replaces.

`pupil_24_realistic_world_direct_routes.pt` is the network of the `practice_24` row, and from 2 to 4 December 2026 was the network kept (the user's decision): `fly --model kept` flew it, with the planner with its direct routes for a teacher (the settings in `pupil_24_realistic_world_direct_routes.teacher.json` beside it, the same as `planner_with_direct_routes.json`) and the crews that fly as real ones do. A network with no `.teacher.json` beside it flies with the first network's teacher unless `--planner` says otherwise. `pupil_06_one_at_a_time.pt` is the network of the `practice_06` rows and `pupil_07_busy_hours_go_arounds.pt` that
of the `practice_07` rows, and `pupil_08_practice_round_1.pt` that of the `practice_08` row (17 cues; 436,849 weights each). To fly one as in the row "a slower speed given at once"
(the code's way of flying now; the rows above it were flown before that):

    PYTHONPATH=. python -m approach.ai.pupil fly --model runs/pupil/pupil_07_busy_hours_go_arounds.pt --sessions 48 --descents by_height --slowing drawn --out runs/pupil/again

(`--descents by_height --slowing drawn` is the world every row up to `practice_19` and `practice_21` was flown in. From 1 December `fly` and `teach` fly the realistic world unless told otherwise, as the rows from `practice_20` on that say "crews ... as real ones do" were.)

What they learnt from (not kept here: about 70 MB of recordings, made again by the commands in the module's notes):
100 hours of the teacher alone (seed 3001), 100 disturbed (seed 6001, noise 0.05), 60 disturbed with a pupil aboard
(seed 6002, noise 0.08) and 60 more (seed 6003), all from training hours; and for the second, 60 busy hours more
(seed 6004, 20 or more real arrivals in the hour, about one arrival in six made to go around for practice).

All of these were flown before the planner's rule against turning an aircraft in where it would have to reverse
(`release_turn`) was merged on 29 November. The first minutes of each session are the planner's, so a flight made
again now can differ a little from its row.

Real traffic: [adsb.lol](https://www.adsb.lol), ODbL 1.0.

`live_hours_flown_again.csv`: the five live hours shadowed so far (`runs/shadow`), flown again offline from the
arrivals each handed over (`python -m approach.live.shadow refly`), three times each with different crews, by the pupil
of `practice_08` alone and by the planner alone. The pupil landed all 201, with 15 losses of separation and 14
go-arounds at 16.83 minutes per arrival; the planner alone 5 and 2 at 16.73.

`fresh_busy_hours_*.csv` and `aside_busy_hours_*.csv`: two more measures of what practice did, each 48 busy training
hours (13 or more real arrivals) flown alone by the pupil before practice (`07`), after one round (`08`) and after two
(`09`). The fresh hours (seed 7002, 941 arrivals) had not been learnt from by the first two, and were practised on in
the second round; the hours kept aside (seed 7999, 906 arrivals) are never practised on or learnt from.

| Hours | Before practice | After one round | After two |
| --- | --- | --- | --- |
| Fresh: losses of separation / go-arounds / minutes per arrival | 142 / 82 / 17.93 | 129 / 63 / 17.74 | |
| Kept aside | 105 / 62 / 17.63 | 67 / 44 / 17.39 | 86 / 50 / 17.51 |

`aside_busy_hours_11_learnt_from_trying_flights.csv`: the hours kept aside flown alone by the pupil of `practice_11`: 77 losses of separation, 41 go-arounds, 17.34 minutes per arrival.

`aside_busy_hours_15_as_it_is.csv` and `aside_busy_hours_15_turn_in_for_wind_as_said.csv`: the hours kept aside flown alone by the `practice_08` pupil as it is (906 landed, 66 losses of separation, 42 go-arounds, 17.36 minutes per arrival) and with `--turn-in track` (905 landed, 85, 58, 17.59).

`aside_busy_hours_13_tried_answers_counting_100_times.csv`: the hours kept aside flown alone by the pupil of `practice_13`: 905 of 906 landed, 66 losses of separation, 39 go-arounds, 17.27 minutes per arrival.

`test120_10_trying_before_speaking.csv`: the 120 test sessions (seed 2026, test hours; 1,785 arrivals) flown once by the
pupil of `practice_08` trying before it speaks (`fly --test --trying 2`), to report: 1,763 landed, 21 losses of
separation, 32 go-arounds and 99 gaps inside the minimum, at 17.54 minutes per arrival. Twenty of the 22 aircraft that
did not land were in the busiest session (36 arrivals), where it landed 16. The planner alone on the same sessions: 1,785
landed, 62, 15, 47, 17.50; the planner with its look-ahead: 1,785, 1, 0, 0, 17.32
([`runs/lookahead/test120_sim5_director.csv`](../lookahead/test120_sim5_director.csv)).

`test120_18_trying_with_the_30_november_defaults.csv`: the 120 test sessions flown once by the same pupil trying before it speaks as it is from 30 November (`fly --test --trying 2`, with the idle-runway look, the turn-in headings and close gaps as trouble on; commit 34ee38c, carried on at b505a2e with `--part` after the machine restarted 77 sessions in, their rows kept): 1,784 of 1,785 landed, 14 losses of separation, 16 go-arounds, 3 approaches broken off, 6 gaps inside the minimum, 17.25 minutes per arrival. The busiest hour (session 76, 36 arrivals): all landed, 1 loss of separation, 29.3 minutes per arrival, where `test120_10` landed 16.

`test120_41_network_kept_from_4_december_trying.csv`: the 120 test sessions flown once by the network kept from 4 December (`pupil_32_hard_hours.pt`) trying before it speaks as trying stands, in the standard world (`fly --model kept --test --trying 2`, commit 89046e2): 1,784 of 1,785 landed, 1 loss of separation, 9 go-arounds, no approach broken off, 3 gaps inside the minimum, 16.84 minutes per arrival. Beside `test120_18`: 13 losses of separation fewer (5 to 22) and 0.41 minutes per arrival quicker (0.21 to 0.68), beyond chance. The busiest hour (session 76, 36 arrivals): all landed, no loss of separation, 23.6 minutes per arrival. The real controllers on the same hours, scored by the same code: 4 losses of separation, 14 go-arounds, 17.8 minutes per arrival.

`test120_42_stage3_world_from_handover_turns.csv` (`fly_test120_42.sh`): the 120 test sessions flown once on 8 December
as the user decided: the network kept, trying with the turns away from traffic, from each arrival's handover, with
Gatwick's departures, the departure controller and the other traffic, in the trial world. 1,785 of 1,785 landed, 2
losses of separation between arrivals, none with a departure or other traffic, 2 go-arounds, 2 pairs inside the
spacing, 16.85 minutes an arrival; 1,912 departures all gone. The plan has the rest.

**The look for a way straight in on the practice sessions that land on 08R** (4 and 5 December; `fly --trying 2 --way-in`). The eleven sessions are 4, 11, 14, 17, 24, 27, 33, 37, 39, 45 and 46 of the 48 (182 arrivals); as it stands they are the same rows of `practice_33`.

| The eleven 08R practice sessions, the network kept trying | File | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| As it stands | rows of `practice_33_first_hard_hours_pass_trying.csv` | 182 | 0 | 1 | 1 | 17.90 |
| As it stands, nothing changed but the draws (`--try 1`) | `practice_46_08r_network_kept_trying_other_draws.csv` | 182 | 0 | 1 | 1 | 17.75 |
| The way straight in, fourth version (e8d8336): 5 brought straight in at 90 looks | `practice_44_08r_way_straight_in_fourth_version.csv` | 182 | 0 | 2 | 1 | 17.79 |
| The sixth version (with an expedite; a steep way in turned down runs on at its speed): 9 brought straight in, 23 left to run on | `practice_45_08r_way_straight_in_sixth_version.csv` | 182 | 0 | 2 | 0 | 17.47 |

Nothing changed but the draws moves a session by up to 0.7 minutes per arrival and the eleven together by 0.15. `practice_47_way_straight_in_with_its_extra_crews_drawn_apart.csv` is the sixth version with its extra crews drawn from each look's own draws, so that a flight is the same as one without the look until an aircraft is brought in or left to run on: ten of the 08R sessions (session 11, two arrivals, not flown) and ten that land on 26L (2, 3, 5, 7, 9, 13, 19, 21, 25, 28). On the ten 08R sessions: 17.66 minutes per arrival against 17.94, 2 go-arounds against 1, no gap inside the minimum against 1, no losses of separation either way; quicker or level in eight, slower in two (39 and 45). On the ten 26L sessions (202 arrivals): 15.95 against 16.02, 1 go-around each, 2 gaps inside the minimum against 1, no losses of separation; five sessions the same to the last digit, 8 brought straight in at 38 looks. The same six practice sessions flown with the look for time and an expedite above 10,000 ft (`--hurry`, not kept in the repository: 14, 13, 28, 31, 25, 19) came out at 15.63 minutes per arrival against 15.62 with the look for time alone and 16.13 as it stands: the expedite added only in the 08R session.

**The safeguards, and the three options with them** (5 and 6 December). [`all/`](all/README.md): the twelve hard hours on two sets of draws with the safety check's margin and stack rules and trying's catch-up, alone and with the look for a way straight in, the look for time and the look for a shorter final; the table and the verdict are in its README (neither meets the rule for a change on the hard hours; both do on the live hours, [`runs/shadow/flown_again`](../shadow/flown_again/README.md)). [`margin/`](margin/) holds the twenty-four hours flown with the margin as it first was and nothing else (803 of 804 landed, 3 losses of separation, 7 go-arounds, 20.44 minutes per arrival), and [`catch_up/`](catch_up/) the hours flown with the margin's earlier forms and the catch-up while the stack rules were being found: partial sets, kept as flown.
