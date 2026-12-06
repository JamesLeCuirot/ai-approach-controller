# The teacher with priority for an emergency (stage 4)

The planner the trained network is taught from, flown alone on the 48 practice sessions (seed 2028) with an aircraft that declares an emergency twenty minutes into each: the last in the queue of those at least 12 NM out and not yet on the final approach (`fly --share 1 --emergency 20 0.9`). Flown on 6 December 2026 from the branch `wip/teach-scenarios`. The planner alone loses separation on these sessions as it always has (the network taught from it, trying before it speaks, has none); what is measured here is what its priority does for the emergency.

`teacher_with_priority.json` is the teacher's settings with `"priority": true`: an aircraft in an emergency is first among the aircraft not yet released. The landing order is planned again the moment it declares, it is the first looked at to be brought straight in and the first to leave for the runway, ahead of every aircraft holding or on its way to a stack. Among the aircraft already released it takes the earliest place that delays none of them, as any arrival does; none is moved back for it.

| The planner alone, 48 sessions, 753 arrivals, 46 emergencies landed | File | Losses of separation | Go-arounds | Minutes per arrival | The emergency: minutes from declaring to landing | Landed ahead of it |
| --- | --- | --- | --- | --- | --- | --- |
| No priority | `teacher_alone_no_priority.csv` | 33 | 9 | 17.04 | 14.8 | 90 |
| Priority: first among those not yet released | `teacher_alone_priority.csv` | 36 | 12 | 17.06 | 14.4 | 82 |
| A fuller form: released aircraft that would not land a gap ahead of it are moved back | `teacher_alone_priority_moving_released_aircraft_back.csv` | 36 | 13 | 17.11 | 14.6 | 80 |
| That, and the emergency ordered among those on base once on its downwind | `teacher_alone_priority_ordered_among_those_on_base.csv` | 47 | 20 | 17.40 | 16.0 | 94 |

With the priority kept, the emergency landed sooner by half a minute or more in seven sessions (by 2.4, 2.8, 1.2, 3.9, 0.5, 0.6 and 4.1 minutes: the ones where it was waiting its turn) and within half a minute of before in the other 39; in none was it later by half a minute. Two sessions had no aircraft to pick. The fuller forms failed where an aircraft moved back behind the emergency could not take the delay on its downwind: it turned in on time all the same, and the emergency went around behind it (25.7 minutes in session 4 against 16.9).

What the priority does not do. The emergency flies the planner's usual paths at its usual speeds, so it is brought in no faster than any arrival with nothing ahead of it: 14.4 minutes where a straight line at 220 kt to an 8 NM final would take 12.4 on average. One too high to be brought straight in still goes by way of its stack's side; one holding above others in a stack still waits for those below it to leave.

In each file's last columns: the aircraft, how far out it was, its minutes from the call to landing, the least it could have taken (straight to an 8 NM final at 220 kt, or by a base leg 11 NM out where it has to fly past the runway and turn back), and how many aircraft that were not on the final approach when it called landed ahead of it.
