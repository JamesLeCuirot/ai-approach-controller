# The teacher with storm cells (stage 6)

The planner the trained network is taught from, flown alone on the eight busiest practice sessions (seed 2028) with two storm cells drifting across each and crews that go round them by themselves (`fly --share 1 --storms 2 --crews-avoid`). Flown on 6 December 2026 from the branch `wip/weather-seen`.

**The simulated world.** With `--crews-avoid` a crew will not fly into a cell: from the moment it is handed over it looks two and a half minutes along the heading it is flying, turns the least that clears a cell by a mile, and turns back once its way is clear; a crew holding leaves its hold when a cell reaches the hold's area, and says so. Each time a crew turns off its way is counted. The cells drawn for these sessions keep clear of the final approach inside 14 NM and of the two stacks' holding areas (a cell over a stack closes it, and holding somewhere else is a scenario for later).

**The planner** (`"weather": true` in `teacher_with_priority_closures_and_weather.json`): an aircraft goes to the other stack when a cell is coming to its own or lies on its straight way there, and the other is clear; an aircraft is released, or brought straight in, only by a join whose whole way in (to the downwind's end, the base leg, the intercept, the final as far as 14 NM) is clear of weather as it will be flown; one on its downwind is given the nearest such join to the one its place asks for. Where no way is clear it waits.

| The planner alone, 8 busy sessions, 202 arrivals, two cells, crews going round them | File | Landed | Aircraft into a cell | Times a crew turned off its way | Losses of separation | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| Knowing nothing of the weather | `teacher_alone_knowing_nothing_of_the_weather.csv` | 191 | 0 | 118 | 45 | 24.57 |
| With weather | `teacher_alone_with_weather.csv` | 194 | 0 | 86 | 21 | 24.12 |

No aircraft goes into a cell either way: the crews see to that. Planning round the weather halves the planner's losses of separation (the planner alone loses separation on busy sessions as it always has: 16 on these eight with clear skies) and takes a quarter off the times a crew has to turn away. Two sessions stay slow whoever plans: in sessions 17 and 35 a cell sits on the base leg for twenty minutes or more, no way in is clear, and the traffic waits in the stacks (32 and 46 minutes per arrival; the aircraft not landed are still holding when the session ends). A north-side downwind, or a shorter final than 11 NM, would be the ways round that, and neither is in the planner.

Before the cells were kept clear of the stacks and the crews avoided from handover (the same eight sessions, first draws): 12 aircraft into a cell, all of them holding where a cell drifted over a stack, just handed over with a cell ahead, or never yet given a heading.
