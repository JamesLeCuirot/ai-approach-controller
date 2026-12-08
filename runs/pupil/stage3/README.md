# Stage 3: departures and the other traffic (7 and 8 December 2026)

The records behind the plan's section [Stage 3: departures and the other traffic in the simulated world](../../../docs/project-plan.md#stage-3-departures-and-the-other-traffic-in-the-simulated-world-7-and-8-december).
Every flight is on the eight busiest practice sessions (35, 17, 6, 7, 10, 20, 28, 24) unless it says otherwise.
The options (`fly --departures`, `--others`, `--departure-control`, `--traffic-turns`, the planner's
`departure_gaps`) are all off unless asked for.

| Files | What was flown |
| --- | --- |
| `planner_alone_<n>.csv`, `planner_alone_gaps_<n>.csv` (`fly_planner_gaps.sh`) | the planner alone with departures, without and with gaps left for them |
| `kept_alone_departures_first_<n>.csv` | the network kept alone with departures, before the safety check saw them |
| `kept_alone_departures_others_<n>.csv` (`fly_others_alone.sh`) | the network kept alone, with departures and the other traffic, the safety check seeing both |
| `kept_alone_departure_control_<n>.csv` (`fly_departure_control_alone.sh`) | the same with the departure controller |
| `lesson_alone_dep_<n>.csv`, `lesson_alone_kept_<n>.csv` (`fly_departure_lesson_alone.sh`) | the departure network (`../pupil_61_departures.pt`; `record_departure_lesson.sh`, `fit_departure_lesson.sh`, `teacher_with_departure_gaps.json`) and the network kept, alone with departures |
| `kept_trying_departures_<n>.csv` (`fly_departures_trying.sh`) | the network kept, trying before it speaks, with departures only |
| `kept_trying_departures_control_others_<n>.csv`, `lesson_trying_departures_control_others_<n>.csv` (`fly_trying_departures_control_others*.sh`) | the network kept and the departure network, trying, with departures, the departure controller and the other traffic |
| `practice48/kept_session_<n>.csv`, `practice48/dep_session_<n>.csv` (`practice48/fly*.sh`) | the same on all 48 practice sessions |
| `traffic_turns/` | trying's turns away from traffic (its own README) |

The sessions with a copy of one of Gatwick's arrivals in the other traffic (fixed 7 December, `on_a_final`) were
flown again without it; the other sessions fly the same either way. The real controllers' figures for the same
hours come from `approach.data.other_traffic.real_losses_with_traffic`; the departure controller's check against
the real hours is `scripts/departure_control_check.py`. The release rules' own wait with the real arrivals (the
departures' yardstick: 0.68 minutes on average over the 48 practice sessions, 1.07 on the eight busiest) is
`scripts/release_check.py`.
