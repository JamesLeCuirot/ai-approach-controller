# The planner alone: options compared session by session

Each file is the planner flying training sessions with no look-ahead, one row a session, scored as every controller
is. The story of each is in the [project plan](../../docs/project-plan.md).

`release96.csv`: where an aircraft may be released from its stack, inside the radar manoeuvring area only or from
outside it (the planner's `release_where`), on 96 training sessions (seed 2027, 1,614 arrivals).

`turn_in_*.csv` (30 November): the heading an aircraft is turned onto to meet the final approach line, fixed at 30
degrees off the runway's course (`intercept="heading"`) or allowing for the wind (`intercept="track"`), like for
like, in today's simulator with drifting crews. `practice48`: the 48 practice sessions (seed 2028, 753 arrivals).
`busy48`: 48 busy training hours (seed 7004, 13 or more arrivals, 974 arrivals), the storm evening of 7 December
2024 among them (session 35).

| File | Arrivals | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| `turn_in_practice48_fixed_heading.csv` | 753 | 20 | 7 | 18 | 17.34 |
| `turn_in_practice48_for_wind.csv` | 753 | 10 | 3 | 21 | 17.17 |
| `turn_in_busy48_fixed_heading.csv` | 974 | 45 | 23 | 48 | 17.82 |
| `turn_in_busy48_for_wind.csv` | 974 | 44 | 17 | 50 | 17.76 |

The traffic is from [adsb.lol](https://www.adsb.lol)'s open ADS-B data (ODbL).
