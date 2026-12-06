# The safeguards' second round on the hard hours and the live hours (6 December 2026)

Work in progress (branch `wip/stack-seen`). The first round (`runs/pupil/all/`, on the main branch) left losses of
separation at the stacks: the stack rules gave a level on predicted tracks and a typical crew's rate. The second round
adds two options, both off unless asked for:

- `--stack-seen` (with `--level-margin`): an aircraft counts as at a stack from when it could be there, two aircraft
  at one stack are separated by height or not at all, and an aircraft already changing height is taken to go on no
  faster than it is seen to be going;
- `--no-final-levels`: trying leaves an aircraft on the localiser at its level.

Flown with `--level-margin 300 --catch-up 300 --stack-seen --no-final-levels` and no option for time:
`bash runs/pupil/stack_seen/fly.sh <hours>` (hard hours, `hard_hour_<n>_safeguards_2[_other_draws].csv`) and
`bash runs/shadow/flown_again/stack_seen/fly.sh` (live hours, `<hour>_safeguards_2.json`).

| Twenty-four hard hours, 804 arrivals | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | Instructions kept back |
| --- | --- | --- | --- | --- | --- | --- |
| As it stands | 804 | 4 | 4 | 24 | 20.15 | 1,104 |
| The safeguards, first round | 801 | 1 | 7 | 19 | 20.59 | 3,325 |
| The safeguards, second round | 800 | 2 | 7 | 14 | 20.77 | 3,948 |

| Thirteen live hours, 210 aircraft | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| As it stands | 212 of 213 | 0 | 2 | 0 | 16.48 |
| The safeguards, first round | 213 | 0 | 0 | 0 | 16.45 |
| The safeguards, second round | 213 | 0 | 0 | 0 | 16.38 |

On the live hours the second round is clean and a little quicker. On the hard hours it is no better than the first:
fewer close gaps, the same go-arounds, four aircraft unlanded and 0.6 minutes per arrival more than the network as it
stands (slower in 15 hours, quicker in 9). Its two losses of separation were flown again and traced: two aircraft
just taken out of one hold, one climbed to the level the other was coming down to, judged by predicted tracks through
large turns (2.0 NM, 812 ft); and an aircraft catching another up from above two and a half minutes after its
clearance, beyond the check's look-ahead (0.8 NM, 874 ft). Not a gain on the hard hours; everything stays off.
