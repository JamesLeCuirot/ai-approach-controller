# The yardstick: close calls (20-21 December 2026)

Losses of separation are now rare and scattered. The standard has about one for every 300 arrivals on busy hours,
so tens of hours can't tell two good controllers apart. This check asked whether counting close calls as well
would show a difference sooner.

A close call is a pair of arrivals less than 1,000 ft apart that came within a set share of their horizontal
minimum, away from the runway. The minimum is 3 NM, or 2.5 NM when both are established on the final within
10 NM. Each pair counts once a session. Every flight now records four bands
(`approach.scoring.CLOSE_CALL_RATIO` and `CLOSE_CALL_BANDS`):

| Column | Within | Distance |
| --- | --- | --- |
| `close_calls` | 10% of the minimum | 3.3 NM (2.75 NM on the final) |
| `close_calls_120` | 20% | 3.6 NM (3 NM) |
| `close_calls_133` | a third | 4 NM (3.33 NM) |
| `close_calls_150` | half | 4.5 NM (3.75 NM) |

## What was flown

The 32 change hours (seeds 9505 and 9705, the busiest 13 of the training days with a change of runway at minute
25), in the standard of 18 December, four ways, from the frozen code at `882f5cf` (`fly.sh`):

- `std`: today's network. Its losses came out exactly as in its earlier records, so counting close calls changed
  nothing in the flying.
- `std_reseed`: the same with trying's draws from another seed. Any difference from `std` is chance alone.
- `seed2`: seed 2 of the same fit. It was picked for doing well on these very hours, and 31 fresh hours then
  showed it level with today's network. A good yardstick should find no difference here.
- `notry`: today's network without trying (`--trying 0`). A known large difference.

These records were flown when the columns had other names. They have been renamed to the names above.
`python scripts/yardstick_check.py` gives the figures below.

## What it showed

| 32 change hours | Losses of every kind | Close calls 3.3 NM | 3.6 NM | 4 NM | 4.5 NM | Go-arounds |
| --- | --- | --- | --- | --- | --- | --- |
| `std` | 8 | 40 | 86 | 162 | 226 | 9 |
| `std_reseed` | 9 | 52 | 99 | 159 | 247 | 6 |
| `seed2` | 0 | 38 | 86 | 161 | 224 | 12 |
| `notry` | 170 | 151 | 194 | 253 | 314 | 63 |

How strongly each measure sees each difference (paired t over the 32 hours; about 2 or more is a real difference):

| Difference | Losses between arrivals | Losses of every kind | 3.3 NM | 3.6 NM | 4 NM | 4.5 NM |
| --- | --- | --- | --- | --- | --- | --- |
| Chance alone (`std` v `std_reseed`) | 0.00 | −0.23 | −1.46 | −1.29 | +0.26 | −1.61 |
| Another seed (`std` v `seed2`) | +2.25 | +2.78 | +0.20 | 0.00 | +0.06 | +0.11 |
| Without trying (`std` v `notry`) | −5.49 | −7.05 | −7.08 | −6.16 | −4.44 | −4.63 |

Hour by hour over all 128 hours, close calls at 3.3 NM go with losses between arrivals most closely (correlation
0.80, against 0.70, 0.64 and 0.55 for the wider bands). Without the `notry` hours the link is weak for every band
(0.17 to 0.32).

- **The tight band is the one to use.** At 3.3 NM close calls see the known large difference at least as clearly
  as losses do, and more clearly than losses between arrivals alone. The wider bands see it less clearly: they
  count mostly tight but safe spacing.
- **It wasn't fooled by the seed that was picked for these hours.** Seed 2 was chosen for its few losses here, so
  losses said it was better (t 2.8), which the fresh hours showed was luck. Close calls played no part in choosing
  it and found no difference.
- **The gain is modest.** For a good controller close calls are about five times as common as losses. A large
  difference shows in roughly 40% fewer hours than with losses between arrivals, and about as fast as with losses
  of every kind. Small differences still need many hours. Close calls add to losses; they don't replace them.

So `close_calls` is now the 3.3 NM band, alongside losses of separation in every flight and in the benchmark.

## Our AI against the real controllers (21 December)

The real controllers' rows on the 120 test hours were scored again with close calls
(`runs/benchmark/real_controllers.csv`), and our AI's test hours were flown again from the same code to count them
(`runs/pupil/fly_test120_46_close_calls.sh`). Every other figure in all 120 hours came out exactly as in the record of
19 December, which now carries the close calls too (`runs/pupil/test120_46_standard_18_december.csv`).

| 120 test hours | Losses between arrivals | Close calls 3.3 NM | 3.6 NM | 4 NM | 4.5 NM |
| --- | --- | --- | --- | --- | --- |
| Real controllers | 4 | 7 | 18 | 37 | 69 |
| Our AI | 2 | 47 | 96 | 220 | 362 |

Our AI has half the losses but nearly seven times the close calls. To see where, eight of its test hours with close
calls were flown again keeping every position (`where/`, `scripts/keep_flight.py`; each came out as its record) and
each close call found at its closest (`scripts/close_calls_where.py`). The real controllers' seven were found the same
way from their tracks (`scripts/close_calls_where_real.py`).

| Where the pair was | Our AI (16 found in 8 hours) | Real controllers (7 in 120 hours) |
| --- | --- | --- |
| One joining the final about 3 NM from another on it or lining up | 11 | 2 |
| In line on the final | 2 | 5 |
| Being vectored elsewhere (downwind, base) | 2 | 0 |
| In or leaving a hold | 1 | 0 |

The real controllers' close calls are pairs in line on the glide path, one at about 7 NM and the next at 10 to 11 NM,
where the minimum goes from 2.5 to 3 NM. Our AI's are mostly at the join: it turns an aircraft onto the final about
3 NM from another at nearly the same height. The real controllers leave more room there.

With trying's margin of 0.4 NM made standard (`runs/pupil/join_margin`), the 120 test hours were flown once more on
21 December (`runs/pupil/test120_47_standard_21_december.csv`):

| 120 test hours | Losses between arrivals | Close calls 3.3 NM | 3.6 NM | 4 NM | 4.5 NM | Go-arounds |
| --- | --- | --- | --- | --- | --- | --- |
| Real controllers | 4 | 7 | 18 | 37 | 69 | 14 |
| Our AI, 18 December | 2 | 47 | 96 | 220 | 362 | 1 |
| Our AI, 21 December (the margin) | 1 | 9 | 43 | 149 | 288 | 3 |

In the tight band it is now close to the real controllers. Further out it still runs more pairs near the minimum.
