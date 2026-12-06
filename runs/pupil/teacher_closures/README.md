# The teacher with a closed runway (stage 5)

The planner the trained network is taught from, flown alone on the eight busiest practice sessions (seed 2028) with the runway closed from minute 20 to minute 30 of each, told five minutes before (`fly --share 1 --closed 20 30`). Flown on 6 December 2026 from the branch `wip/planner-closures`. An aircraft that comes within 2 NM of a closed runway goes around.

`teacher_with_priority_and_closures.json` is the teacher's settings with `"closures": true` (and the priority for an emergency of [`../teacher_priority`](../teacher_priority/)). The planner then keeps landings out of a closure it has been told of: a landing time from half a minute before the runway closes until a minute after it opens is moved to that minute after. An aircraft not yet released waits in its stack; one on its downwind that cannot take the wait there goes back to its stack; one on base or cleared for the approach, and not yet on the localiser, is taken off its approach and brought round. One already on the localiser cannot be taken off it in the simulated world, and goes around if the runway is closed when it gets there.

| The planner alone, 8 busy sessions, 202 arrivals, runway closed for ten minutes | File | Landed | Go-arounds | of them at the closed runway | Losses of separation | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| Knowing nothing of the closure | `teacher_alone_knowing_nothing_of_the_closure.csv` | 202 | 39 | 35 | 28 | 24.51 |
| With closures | `teacher_alone_with_closures.csv` | 202 | 10 | 5 | 36 | 24.47 |

Thirty of the 35 go-arounds at the closed runway are gone, at the same minutes per arrival. The five left are aircraft that were on the localiser when the closure was told, or that the wait did not fit. The planner alone loses separation on these busy sessions as it always has, and a closure sends more traffic to the stacks, where it loses most: 36 against 28. The network taught from it, trying before it speaks, is what is measured on safety.

For comparison, the network kept, trying before it speaks, with nothing known of the closure, on session 35: 27 landed, no loss of separation, 6 go-arounds (all at the closed runway), 22.8 minutes per arrival against 17.8 with the runway open. Shown the closure in its cues but not taught: 5 go-arounds, 23.5 minutes.
