# The twelve hard hours with the safeguards, and with the three options and the safeguards (5 and 6 December 2026)

The network kept (`pupil_32_hard_hours.pt`) trying before it speaks, in the standard world, on the twelve hard hours
(seed 7201, sessions 2 to 13 of 24; 402 arrivals), on two sets of draws. Flown by `bash runs/pupil/all/fly.sh`;
`python runs/pupil/all/tally.py` sets every hour beside the network as it stands.

- **The safeguards** (`hard_hour_<n>_safeguards[_other_draws].csv`): the safety check's margin with its stack rules
  (`--level-margin 300`) and, in trying's copies, an aircraft catching another up from above counted as a loss of
  separation, with a level tried for an aircraft told none (`--catch-up 300`).
- **The three options and the safeguards** (`hard_hour_<n>_options_safeguards[_other_draws].csv`): the same with
  the look for a way straight in, the look for time and the look for a shorter final (`--way-in --quicker --shorter`).
- **As it stands**: `../hard_hours_12_first_hard_hours_pass_trying.csv` and
  `../hard_hours_12_network_kept_trying_other_draws.csv`.

| Twenty-four hard hours, 804 arrivals | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | Instructions kept back |
| --- | --- | --- | --- | --- | --- | --- |
| As it stands | 804 | 4 | 4 | 24 | 20.15 | 1,104 |
| The safeguards | 801 | 1 | 7 | 19 | 20.59 | 3,325 |
| The three options and the safeguards | 803 | 3 | 9 | 18 | 20.60 | 3,834 |

| By set of draws (402 arrivals each) | First: losses, go-arounds, gaps, minutes | Other: losses, go-arounds, gaps, minutes |
| --- | --- | --- |
| As it stands | 1, 3, 10, 20.25 | 3, 1, 14, 20.04 |
| The safeguards | 0, 6, 12, 20.57 | 1, 1, 7, 20.60 (399 landed) |
| The three options and the safeguards | 1, 8, 9, 20.66 | 2, 1, 9, 20.53 (401 landed) |

Neither meets the rule for switching a change on (no more losses of separation and no worse elsewhere): the safeguards
have three losses of separation fewer and three go-arounds more, are 0.44 minutes per arrival slower (slower in 13
hours, quicker in 9) and left three aircraft of the heaviest hour unlanded at its end; with the options as well the
losses of separation are back to three. On the thirteen recorded live hours both do meet it
(`runs/shadow/flown_again/README.md`). Everything stays off.

`before_the_level_change/` holds the eight hours flown before trying could give a level to an aircraft told none (one
of them with the loss of separation that change was made for). The flights the losses were traced from were flown
again with `scripts/keep_flight.py` and read with `scripts/trace_loss.py`; they are not kept here.
