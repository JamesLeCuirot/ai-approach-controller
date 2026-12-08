# Stacks in order: three rules of the safety check, flown (stage 4)

Flown on 7 December 2026 from the branch `wip/stack-order`. Stage 4 asks for stacks built and emptied in order. Every flight here counts it (`fly --stack-order`): how many aircraft left a stack, how many of them out of turn (while one that began to hold at that fix before them was still holding; an emergency's leaving is in turn) and how many from above (while another was holding more than 300 ft below).

The rules are options of the safety check, off unless the environment variable `APPROACH_STACK_ORDER` is set. Each keeps an instruction back; none changes one; an emergency is never kept back.

| `APPROACH_STACK_ORDER` | What is kept back |
| --- | --- |
| `first` | Taking an aircraft out of its hold while one that began to hold at that fix before it is still holding there |
| `bottom` | Taking one out while another is holding there more than 300 ft below it |
| `built` | As `bottom`, and a level for an aircraft of a stack that is at or below the level of one ahead of it there |

## The networks alone (no trying, a minute a flight)

`bash alone.sh <kept|pair> <practice|closed|rate> <sessions...>` flies each session three ways (off, `first`, `bottom`), `alone_built.sh` the fourth; `python3 tally.py` adds them up. The files are `alone_<kept|pair>_<arm>_<rule>_<session>.csv`. `pair` is the network kept with the fifth taught network answering while a surprise is told (`--surprise-model`; that network is `../pupil_54_surprises_no_weather.pt`, fitted by `../teaching_round_3/fit5.sh`). Alone, the networks have many more losses of separation than in a flight that counts, whatever the rule: these flights show what a rule does to the stacks.

| | Rule | Landed | Losses of separation | Minutes per arrival | Left a stack | Out of turn | From above | Kept back |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ordinary hours, the network kept, 8 sessions, 202 arrivals | off | 202 | 27 | 18.6 | 56 | 7 | 5 | |
| | `first` | 202 | 26 | 18.6 | 56 | 0 | 4 | 36 |
| | `bottom` | 202 | 23 | 18.5 | 56 | 3 | 0 | 27 |
| Runway closed for ten minutes, the pair, 4 sessions, 112 arrivals | off | 86 | 54 | 37.3 | 76 | 20 | 18 | |
| | `first` | 62 | 45 | 45.4 | 47 | 0 | 11 | 226 |
| | `bottom` | 84 | 57 | 39.5 | 68 | 14 | 1 | 192 |
| | `built` | 82 | 32 | 36.9 | 76 | 26 | 0 | 809 |
| 6 NM asked for half an hour, the pair, 4 sessions, 112 arrivals | off | 97 | 15 | 27.8 | 63 | 6 | 2 | |
| | `first` | 95 | 17 | 29.1 | 61 | 0 | 3 | 72 |
| | `bottom` | 96 | 27 | 28.5 | 61 | 4 | 0 | 3 |
| | `built` | 100 | 13 | 26.9 | 64 | 5 | 0 | 139 |

`first` keeps the order and stops the flow: the network goes on asking for the aircraft it wanted and does not take the first one instead. `bottom` ends the exits from above and leaves some out of turn. `built` does not make the order.

## Why aircraft leave out of turn

`PYTHONPATH=<worktree> python why.py fly <the flight's options>` flies a session with every out-of-turn exit written out (`why_pair_closed_off_6.csv` and `why_pair_closed_built_6.csv` are the two flights' scores). With no rule, all five in session 6 with the runway closed were a later arrival holding below an earlier one and leaving first: the stack had been built out of order. With `built`, the nine left were aircraft that arrived lower than those holding, aircraft sent back from the approach that held low for a few minutes, and aircraft that held for seconds on their way through.

## With trying

`ORDER=bottom bash eval7.sh <kept|pair> <tag> <arm> <sessions...>` (files `<tag>_session_<n>_<arm>.csv`).

| | Landed | Losses of separation | Go-arounds | Minutes per arrival | Left a stack | Out of turn | From above |
| --- | --- | --- | --- | --- | --- | --- | --- |
| The network kept, practice session 6 (row 6 of `../practice_33_network_taught_on_with_hard_hours_trying.csv`, counted in a later flight) | 28 | 0 | 0 | 21.2 | 18 | 3 | |
| With `bottom` (`kept_bottom_session_6_practice.csv`) | 28 | 0 | 0 | 21.3 | 19 | 2 | 0 |

The plan has what this means for the stage ([Stacks in order](../../../docs/project-plan.md#stacks-in-order-three-rules-tried-in-the-safety-check-and-why-none-of-them-makes-it-so-7-december)).

**`bottom` with trying on the eight busiest sessions** (8 December; `trying_bottom_<n>.csv`, flown by
`../ladder/fly_trying.sh` with `APPROACH_STACK_ORDER=bottom`; without the rule: `../ladder/trying_kept_<n>.csv`):

| Eight busiest, 202 arrivals | Losses of separation | Go-arounds | Pairs inside the spacing | Minutes per arrival | Off a stack out of turn | from above |
| --- | --- | --- | --- | --- | --- | --- |
| The real controllers (`scripts/real_stack_order.py`) | | | | | 4 of 58 | 0 |
| The network kept | 0 | 3 | 3 | 18.15 | 5 of 57 | 4 |
| The network kept with `bottom` | 0 | 2 | 2 | 18.06 | 6 of 59 | 1 |

The one exit from above left with the rule (session 17) came between the instruction and the aircraft leaving its
hold: the rule looks when the instruction is given, the count when the aircraft stops holding.
