# The "ahead" stack rule (12 December 2026)

Why: under `built` (the standard from 11 December), aircraft still left a stack out of turn. Eight busiest hours with
stacks were flown again under `built` with every position kept (`../held_stacks/trace_built.sh`, the records in
`../held_stacks/traced_built`): 106 real holds, 12 of them left out of turn (11.3%), none from above, 1 loss of
separation and 4 go-arounds. Every one of the 12 was a pair that reached the stack 10 seconds to 3 minutes apart
(most within 100 seconds), the second lower than the first because it had been given its level early: often at
handover, 45 NM out, before the first had been handed over or sent to the stack (`scripts/ooturn_list.py`,
`scripts/ahead_gap.py`). It held below the first and left first.

`--stack-rule ahead` (APPROACH_STACK_ORDER=ahead; off) is `built` and one more refusal: among aircraft still on their
way to a stack, none is given a level at or below that of one on its way there more than 2 NM nearer the fix.

Flown in the standard of 11 December on the eight busiest practice hours of each kind (`fly.sh`, from 1eddd5f),
against `built` on the same hours (`../held_stacks/order`). Stopped after 18 of the 48 hours (two container restarts
had stopped it twice, and it was plainly not a gain); `scripts/cmp_rules.py` makes the table:

| Same hours | Losses of separation | Go-arounds | Pairs inside the spacing | Real holds out of turn |
| --- | --- | --- | --- | --- |
| Closed runway, 8 hours, `built` / ahead | 0 / 1 | 7 / 5 | 4 / 1 | 9 of 59 / 5 of 51 |
| Landing rate, 6 hours | 0 / 0 | 1 / 1 | 2 / 0 | 2 of 35 / 5 of 37 |
| Change of runway, 3 hours | 1 / 3 | 2 / 2 | 0 / 1 | 0 of 4 / 1 of 4 |
| Storms, 1 hour | 0 / 0 | 0 / 0 | 0 / 0 | none |
| All 18 hours | 1 / 4 | 10 / 8 | 6 / 2 | 11 of 98 / 11 of 92 |

The order of the stacks did not change, and there were more losses of separation. As the traces showed, most of the
low levels were given before the other aircraft was on its way, where a refusal at the time cannot see it. The rule
stays an option, off.
