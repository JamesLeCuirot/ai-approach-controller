# Stage 6 checked on 100 fresh storm hours (17 December 2026)

The standard on `main` at 31781e2, flown on 100 training-day hours with storms never used to choose anything (seed
9604, two moving cells an hour, `--crews-avoid`; days `train` and `train2`, 13 arrivals or more; one hour drawn had no
arrivals). `fly.sh` is the script as run. Stage 6's gate is no aircraft into a storm cell and no loss of separation.

| 100 fresh storm hours | |
| --- | --- |
| Arrivals, landed | 1,926, 1,926 |
| Storm cells | 200 |
| Aircraft into a cell | 9, in 6 hours (34, 49, 55, 57, 58, 97) |
| Losses of separation | 8 (7 between arrivals, 1 with a departure), in 7 hours (9, 11, 26, 30, 38, 58, 81) |
| Go-arounds | 5 |
| Pairs inside the spacing | 7 |
| Minutes per arrival | 17.72 |
| Aircraft taken off a stack | 29, 3 out of turn, none from above |

The gate isn't met. The 16 storm hours of the stocktake (`../stocktake_17dec`) had neither a cell entry nor a loss,
which these 100 show was partly luck: about one hour in sixteen has an entry and one in fourteen a loss.

An entry is counted when an aircraft that was outside every cell is inside one, so it includes a cell moving onto an
aircraft as well as an aircraft flown into a cell. Which of these the 9 were is the next thing to trace.
