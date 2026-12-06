# The teacher with priority for an emergency (stage 4)

The planner the trained network is taught from, flown alone on the 48 practice sessions (seed 2028) with an aircraft that declares an emergency twenty minutes into each: the last in the queue of those at least 12 NM out and not yet on the final approach (`fly --share 1 --emergency 20 0.9`). Flown on 6 December 2026 from the branch `wip/teach-scenarios`. The planner alone loses separation on these sessions as it always has (the network taught from it, trying before it speaks, has none); what is measured here is what its priority does for the emergency.

`teacher_with_priority.json` is the teacher's settings with `"priority": true`: an aircraft in an emergency is first among the aircraft not yet released. The landing order is planned again the moment it declares, it is the first looked at to be brought straight in and the first to leave for the runway, ahead of every aircraft holding or on its way to a stack. Among the aircraft already released it takes the earliest place that delays none of them, as any arrival does; none is moved back for it.

| The planner alone, 48 sessions, 753 arrivals, 46 emergencies landed | File | Losses of separation | Go-arounds | Minutes per arrival | The emergency: minutes from declaring to landing | Landed ahead of it |
| --- | --- | --- | --- | --- | --- | --- |
| No priority | `teacher_alone_no_priority.csv` | 33 | 9 | 17.04 | 14.8 | 90 |
| Priority: first among those not yet released | `teacher_alone_priority.csv` | 36 | 12 | 17.06 | 14.4 | 82 |
| A fuller form: released aircraft that would not land a gap ahead of it are moved back | `teacher_alone_priority_moving_released_aircraft_back.csv` | 36 | 13 | 17.11 | 14.6 | 80 |
| That, and the emergency ordered among those on base once on its downwind | `teacher_alone_priority_ordered_among_those_on_base.csv` | 47 | 20 | 17.40 | 16.0 | 94 |
| Room made (`"priority": "room"`, branch `wip/priority-room`): only aircraft that can take the delay move back | `teacher_alone_priority_room.csv` | 39 | 12 | 17.09 | 14.4 | 80 |

With the priority kept, the emergency landed sooner by half a minute or more in seven sessions (by 2.4, 2.8, 1.2, 3.9, 0.5, 0.6 and 4.1 minutes: the ones where it was waiting its turn) and within half a minute of before in the other 39; in none was it later by half a minute. Two sessions had no aircraft to pick. The fuller forms failed where an aircraft moved back behind the emergency could not take the delay on its downwind: it turned in on time all the same, and the emergency went around behind it (25.7 minutes in session 4 against 16.9).

What the priority does not do. The emergency flies the planner's usual paths at its usual speeds, so it is brought in no faster than any arrival with nothing ahead of it: 14.4 minutes where a straight line at 220 kt to an 8 NM final would take 12.4 on average. One too high to be brought straight in still goes by way of its stack's side; one holding above others in a stack still waits for those below it to leave.

In each file's last columns: the aircraft, how far out it was, its minutes from the call to landing, the least it could have taken (straight to an 8 NM final at 220 kt, or by a base leg 11 NM out where it has to fly past the runway and turn back), and how many aircraft that were not on the final approach when it called landed ahead of it.

## Room made for it (`"priority": "room"`, 6 December, branch `wip/priority-room`)

`teacher_with_priority_room.json`. A third fuller form, built to do what the first two could not. The place the emergency could land in is kept for it from the moment it declares. An aircraft on a downwind that would not land its gap ahead of it moves back behind that place on a longer downwind, but only if it and every aircraft behind it can take the delay there (the longest downwind inside the manoeuvring area and half of what its slowest speeds would take, with half a minute to spare); one that cannot stays ahead. The aircraft holding below it in its stack leave first. An aircraft moved back that reaches its base leg before the emergency reaches its own keeps its place behind it, and no arrival is put in ahead of the emergency on the strength of what it could lose by slowing down.

Flown as the others (48 sessions, the planner alone, `fly --share 1 --emergency 20 0.9`; the two columns before `pupil_aircraft` are the aircraft that left a stack and those of them that left out of turn, `--stack-order`).

What it shows. Room can seldom be made. In 43 of the 48 sessions every figure is the same as with the plain priority: the aircraft already released are near their turn, at their longest downwind, or land ahead of the emergency anyway. In session 31 one aircraft on its downwind could wait, and the emergency landed 13.8 minutes after declaring instead of 17.3; in session 30, 15.2 instead of 15.6. None of the three sessions where the first fuller form made things worse (2, 4 and 18) is changed. Over the 46 emergencies that landed: 14.36 minutes against 14.44. Sessions 17 and 45 have three more losses of separation between them (39 against 36 in all) with the emergency's own time unchanged; the planner alone loses separation on these sessions in any case, and what differs there is where later arrivals were fitted in once nobody could use the emergency's slack.

What is left. With either priority the emergency lands two minutes later than the least it could take (12.4), and that is the planner's own path and speeds, not the order: one released the moment it declared, 26 NM out, still took 13 minutes, the last 12 NM flown at 170 to 140 kt, and one that arrived on the far side of the runway flew the full pattern round. A quicker way in for an emergency (speed kept up, a shorter final, a base leg on its own side) is a further step, not built.

Stacks in order: in these 48 flights 88 aircraft left a stack, one of them out of turn.

