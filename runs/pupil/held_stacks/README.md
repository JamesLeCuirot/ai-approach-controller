# Stacks in order: a count like the real one, and stacks worked as a ladder (11 December 2026)

Stage 4 asks for stacks built and emptied in order. The real controllers' yardstick (`scripts/real_stack_order.py`):
over 106 days, 5.9% of 7,213 aircraft taken off a stack left out of turn and 1.2% from above. A real hold is found
in a real track by 300 degrees or more of turn near the fix, so an aircraft told to hold and taken out seconds later
can never be counted there; the flights counted it. Flights with `--stack-order` now also count only aircraft that
have turned 300 degrees holding there (`held_stack_exits`, `_out_of_turn`, `_from_above`; `env.HELD_TURN_DEG`).

The current standard (the trial-world network trying with the pair, the decided world, the stall guard; the change
with the cutoff and the climb-out check) on the eight busiest practice sessions, ordinary and with each surprise,
flown again for the count (`held/`, `fly.sh`, from a90c0ec; the flights otherwise those of `../stocktake`):

| Eight busiest hours | Exits as counted before | Out of turn | From above | Real holds | Out of turn | From above |
| --- | --- | --- | --- | --- | --- | --- |
| Ordinary | 66 | 8 | 2 | 13 | 1 | 1 |
| An emergency | 60 | 5 | 1 | 12 | 0 | 0 |
| A lower landing rate | 128 | 23 | 3 | 65 | 10 | 2 |
| A closed runway | 136 | 24 | 6 | 57 | 8 | 3 |
| Storms | 68 | 12 | 3 | 37 | 4 | 1 |
| A change of runway | 88 | 21 | 3 | 34 | 12 | 2 |
| All | 546 | 93 (17.0%) | 18 (3.3%) | 218 | 35 (16.1%) | 9 (4.1%) |

Counted like the real ones the stacks are hardly better: 16.1% out of turn and 4.1% from above, against the real
controllers' 5.9% and 1.2%, the gap in the surprise hours. Every out-of-turn exit after a real hold traced
(`scripts/stack_kinds.py` on the kept change and closed-runway hours) was the lowest aircraft there leaving, under
aircraft that had come before it and sat at FL100 to FL130 for ten or twenty minutes: the stacks are emptied from
the bottom, but built out of order.

**Stacks worked as a ladder** (`fly --stack-steps`, off; `steps/`, `fly_steps.sh`, from a75e950). At each stack the
lowest aircraft holding whose level a thousand feet below is free is told down to it, one a stack at a look, after
the network has spoken and through the safety check; nothing the network says is kept back. The same 48 hours:

| 48 hours | Losses of separation | With departures | Go-arounds | Pairs inside the spacing | Minutes per arrival | Real holds | Out of turn | From above |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Without | 9 | 1 | 13 | 9 | 20.84 | 218 | 35 (16.1%) | 9 (4.1%) |
| With (266 steps) | 12 | 1 | 14 | 13 | 20.80 | 214 | 29 (13.6%) | 9 (4.2%) |

A little more order, at a cost: three more losses of separation (two of them with a lower landing rate) and four
more pairs inside the spacing. Stepping the lowest down cannot mend a stack where a later arrival has already been
put under an earlier one, which is how they go out of order. It stays off.
