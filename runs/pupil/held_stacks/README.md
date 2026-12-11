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

## The refusal rules of 7 December, with the new count

The two rules of 7 December in the safety check (`APPROACH_STACK_ORDER`; `fly_order.sh`, from a90c0ec; `order/`):
`bottom`, no aircraft taken out of its hold while another holds more than 300 ft below it; `built`, as `bottom`, and
no aircraft of a stack given a level at or below that of one ahead of it there. The eight busiest hours with stacks
(ordinary, a lower landing rate, a closed runway, a change of runway), 32 hours:

| 32 hours | Losses of separation | With departures or other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival | Real holds | Out of turn | From above |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| No rule (`held/`) | 9 | 1 | 12 | 7 | 21.57 | 169 | 31 (18.3%) | 8 (4.7%) |
| `bottom` | 13 | 0 | 13 | 4 | 21.64 | 169 | 31 (18.3%) | 0 |
| `built` | 2 | 1 | 16 | 9 | 21.88 | 175 | 23 (13.1%) | 0 |

By kind of hour, losses of separation (all kinds) with no rule, `bottom`, `built`: ordinary 0, 0, 0; a landing rate
1, 2, 1; a closed runway 5, 5, 0; a change of runway 4, 6, 2.

`bottom` ends the exits from above and does nothing for the order, with four more losses of separation. `built`
ends the exits from above, brings the order part of the way (13.1% out of turn against 18.3%; the real controllers
5.9%) and has far fewer losses of separation, 3 against 10, all of the difference in the closed-runway and
change-of-runway hours, where the stacks fill: it keeps a level an aircraft ahead in the stack holds from being given
to the one behind it. It costs four more go-arounds, two more pairs inside the spacing and 0.3 minutes an arrival.

### `built` on the hours it had not flown

The rest of the 48 practice hours, an emergency and storms (eight busiest hours each), with `built`:

| | Losses of separation | Go-arounds | Pairs inside the spacing | Minutes per arrival | Real holds | Out of turn | From above |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 48 practice hours, no rule (`../stall_guard/practice48`) | 0 | 1 | 1 | 17.08 | | | |
| 48 practice hours, `built` | 0 | 1 | 1 | 17.21 | 26 | 6 | 0 |
| An emergency, no rule / `built` | 0 / 0 | 0 / 0 | 0 / 1 | 18.69 / 18.53 | 12 / 12 | 0 / 0 | 0 / 0 |
| Storms, no rule / `built` | 0 / 1 | 1 / 1 | 2 / 1 | 20.08 / 20.78 | 37 / 38 | 4 / 3 | 1 / 0 |

All six kinds of hour together (the eight busiest of each, 48 hours), against no rule: 4 losses of separation of
every kind against 10, 17 go-arounds against 13, 11 pairs inside the spacing against 9, 21.14 minutes per arrival
against 20.84; of real holds 11.6% left out of turn against 16.1%, and none from above against 4.1%. The gain in
safety is in the hours whose stacks fill (a closed runway, 0 against 5; a change of runway, 2 against 4); on ordinary
traffic it changes nothing in safety and holds a few more aircraft, which then leave out of turn a little more often
(6 of 26 real holds over the 48 practice hours). The stacks are still not in order as the real controllers keep them
(5.9% out of turn).
