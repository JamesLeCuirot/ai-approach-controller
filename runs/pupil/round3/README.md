# Teaching round 3 (21 December 2026 on)

The network learns from every change its look-ahead has tried: 2,256 stored flights of the standard,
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

## The networks taught this way: neither replaces today's

Flying alone, without foresight, on 240 judging hours: `a1` (the first kind of lesson) about level with today's network,
with fewer pairs inside the spacing but more hours that jam; `b1` (the second kind) worse (353 losses of separation
against 262, 95 arrivals not landed against 7, 19.28 minutes an arrival against 18.13).

With the look-ahead, without foresight, `b1` was dropped after ten of the hours that jam (5 losses between arrivals
against 2, 11 close calls against 3, 23.7 minutes against 21.6). `a1` on 25 hours: 3 losses between arrivals against 2,
2 with departures against 4, 18 with other traffic against 8. The lessons came from look-aheads that had foresight,
which may be why; new ones should come from flights without it.

## Flying without foresight (22 December)

The look-ahead's copies and the safety check have read where departures and other traffic really went next. 36 judging
hours (22 ordinary, 14 that jam when the network flies alone), today's network, each figure ordinary / jam
(`with_the_look_ahead.json`, by hour):

| | With foresight (`std_fore`) | Without: seen as on radar, and the learnt guess (`seen_ahead`) |
| --- | --- | --- |
| Losses between arrivals | 1 / 0 | 0 / 1 |
| Losses with departures | 0 / 0 | 2 / 0 |
| Losses with other traffic | 0 / 1 | 3 / 1 |
| Close calls | 2 / 1 | 6 / 2 |
| Go-arounds | 2 / 1 | 6 / 2 |
| Pairs inside the spacing | 0 / 2 | 0 / 0 |
| Not landed | 0 / 6 | 0 / 6 |
| Minutes per arrival | 18.06 / 20.50 | 18.21 / 20.72 |

On the 26 of these hours also flown with nothing in foresight's place (traffic going straight on, and not known until its
saved track begins, `std`), there were 12 losses with departures or other traffic, against 3 with `seen_ahead` and 1
with foresight. `std` was unfair to the AI: the saved tracks begin near the radar manoeuvring areas and have gaps, so
aircraft a controller would have had on radar all along appeared from nowhere.

* `APPROACH_AHEAD=learnt` (`approach/data/ahead.py`): another aircraft's next five minutes are the middle of what the
  twenty most like it did on 40 other days.
* `APPROACH_SEEN_S=120`: traffic is known for two minutes before its saved track begins and through gaps of up to five
  minutes (where it is, never where it goes next).

In at least four of the six losses left the guess was well out a minute or so before: 700 to 1,000 ft in height, or more
than a mile in place. Ways of allowing for that were flown on the same 36 hours, 762 arrivals (`thirty_six_hours.json`):
`--traffic-margin` (`seen_margin`: within half a mile and 300 ft of a loss with traffic counts as one in a copy), and with
it the departure rule (`lev_margin`, `APPROACH_DEP_LEVELS=1`: the simulated departure controller stops a departure 1,000 ft
clear of an arrival, not wherever it happens to be):

| 36 hours | With foresight | `seen_ahead` | `seen_margin` | `lev_margin` |
| --- | --- | --- | --- | --- |
| Losses between arrivals | 1 | 1 | 3 | 0 |
| Losses with departures | 0 | 2 | 1 | 1 |
| Losses with other traffic | 1 | 4 | 2 | 5 |
| Every loss | 2 | 7 | 6 | 6 |
| Close calls | 3 | 8 | 8 | 6 |
| Go-arounds | 3 | 8 | 6 | 6 |
| Pairs inside the spacing | 2 | 0 | 2 | 2 |
| Not landed (all in hour 67) | 6 | 6 | 6 | 6 |
| Minutes per arrival | 18.83 | 19.06 | 19.25 | 19.30 |

Neither is a gain that can be told from chance, and both stay off. (After 17 ordinary hours the margin had looked like one: 2
losses with traffic against 5.) `APPROACH_AHEAD=drawn` (each copy has the others go as one such aircraft did, taken at
random) was stopped after 14 hours, no better than the margin. What does help is round 4's guide (`runs/pupil/round4`).

`gate.py` flies the hours, `gate_score.py` compares, `losses.py` lists the losses with traffic and how far out the guess was.
