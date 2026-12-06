# A change of runway (stage 5)

`pupil fly --change AT_MIN` (branch `wip/runway-change`): the runway in use changes AT_MIN minutes into the session, told ten minutes before.

**How it is flown.** Until the change the session is as any other, with the runway in use closed from the change's time for good: the controllers know of it from ten minutes before, and an aircraft that cannot land before it has to wait (the closed-runway machinery: [`../teacher_closures`](../teacher_closures/)). At the change, once nobody is left on the old runway's localiser or going around from it (four minutes at most), the session is carried on in another, on the other runway: every aircraft in the air is handed over again where it is, on the track, at the level and at the speed it has; the arrivals still to come follow at their times; a planner, a safety check and a controller for the other runway start afresh, and nothing an aircraft had been told carries over. The planner takes the aircraft already in the stacks in the order of their heights. Storm cells go on from where they have drifted to; emergencies and landing rates set for after the change are not carried over yet. The two parts are scored as one session: counts added up, the aircraft in the air at the change counted once, each aircraft's minutes in both parts counted.

Each row says when the change was, when the session was carried on, how many aircraft were in the air then, how many went around at the closed runway, and how long the airport went without a landing.

**The planner alone** on the eight busiest practice sessions (seed 2028), a change at minute 25 (`teacher_alone_change_at_25.csv`; 6 December 2026):

| 8 busy sessions, 202 arrivals | Landed | Went around at the closed runway | Minutes with no landing | Losses of separation | Go-arounds | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| No change (rows of `../teacher_priority/teacher_alone_no_priority.csv`) | 202 | | | 16 | 3 | 18.63 |
| A change at minute 25 | 202 | 0 | 12.5 on average | 59 | 24 | 22.08 |

The change itself is clean: nobody is flown to the closed runway, every arrival lands, and the airport is without a landing for some twelve minutes (ten of them the notice: the planner stops releasing as soon as it is told, since no aircraft it releases then can land before the change). What follows it is not clean with the planner alone: up to ten aircraft are in the stacks at the change, one stack lies beside the new downwind, and the planner releases them in quick succession onto an empty final, where it loses separation as it does in any dense start (26 of the 59 losses are in one session). The network taught from it, trying before it speaks, has none on ordinary days; how it copes with this start is the next thing to fly.

Before the planner took the stacks in the order of their heights (it queued the aircraft as they happened to reach the fix), one session stalled: the first in a stack's queue sat above the rest, could not leave before them, nor they before it, and 8 of 30 landed.
