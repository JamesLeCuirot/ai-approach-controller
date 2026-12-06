# The first teaching round with surprises (begun 6 December 2026)

How the round is made, kept so that it can be made again: the recordings and the fitted network are not in the repository (a recorded hour takes a quarter of a minute to make again; the scripts write to a scratch folder, `SC`, which is the only thing to change in them).

1. `record.sh <sets>` (from the branch `wip/teach-scenarios`) and `record2.sh <sets>` (from `wip/planner-closures`): eleven sets of teacher hours, 880 in all, with the teacher that gives an emergency priority and keeps landings out of a closure ([`../teacher_priority`](../teacher_priority/), [`../teacher_closures`](../teacher_closures/)), in the world where crews come down and slow down as real ones do. Each line of the `case` in them is one `pupil teach` run: its seed, how many sessions, what kind (the teacher alone, disturbed, the network kept aboard, hard hours), and the shares of sessions with an emergency, a spell of a lower landing rate, or a closure drawn in.
2. `fit.sh <name> <passes> [sets]`: the network kept (`pupil_32_hard_hours.pt`) taught on with the sets named: by default six of the eleven (540 hours, some 500,000 pictures), which is what the machine's memory holds beside the flights in the air. The teacher's settings go beside the fitted network, so that it flies with that teacher under it.
3. `eval.sh <network> <tag> <arm> <sessions>`: the fitted network flown on practice sessions, trying before it speaks, with nothing happening (`practice`), an emergency at minute 20 (`emergency`), 6 NM asked from minute 10 to 40 (`rate`), or the runway closed from minute 20 to 30 (`closed`), to set beside the network kept on the same sessions.

Results are written into [the plan](../../../docs/project-plan.md) as they come in.
