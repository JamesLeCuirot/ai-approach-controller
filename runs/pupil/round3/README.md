# Teaching round 3 (21 December 2026 on)

Work in progress. The network learns from every change its look-ahead has tried: 2,256 stored flights of the standard,
about 192,000 looks at an aircraft and a kind of instruction, from 59 real days. No practice hours, no test hours, and
none of the 16 days kept back for judging.

What rounds 1 and 2 got wrong: a gain is measured against the network flying on by itself, but both rounds gave the zero
to the instruction that stood. In 49% of the heading lessons with nothing to gain (17% of levels, 22% of speeds) the
network was about to give another instruction, and the lesson taught it not to.

| Script | What it does |
| --- | --- |
| `common.py` | the 16 judging days, the judging hours |
| `catalog.py` | which real hour each stored flight flew |
| `build.py`, `ids.py` | the lessons, and the real hour each came from |
| `learn.py` | first kind of lesson: the network's own odds times exp(gain / temperature), held to its own flying elsewhere |
| `value.py` | what a change will gain, told from the picture by networks that never saw the day |
| `learn2.py` | second kind of lesson: `learn.py` with those gains, and the network's odds loosened first |
| `judge.py`, `j.sh`, `score.py` | the network flying alone, without foresight, on the judging hours, against another on the same hours and crews |

The scripts are kept as they were run, with the paths of the machine they ran on.
