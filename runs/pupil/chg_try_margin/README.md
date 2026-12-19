# The 32 change hours with trying's margin around the change (19 December 2026)

The 32 change hours (seeds 9505 and 9705) flown with the standard on `main` and trying's margin of 0.5 NM in its
copies from when the cutoff is chosen until 20 minutes after the change (`APPROACH_CHANGE_TRY_MARGIN=0.5`, 3c81b28):
a pair that comes within half a mile of a loss of separation in a copy counts as one there, so trying looks for
changes that part the bunches the change hours' losses came from (`../chg_traces`) by more. `fly.sh` is the script as
run, from a frozen copy of 3c81b28.

| 32 change hours | Losses of separation | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- |
| Trying's margin around the change | 6 | 7 | 4 | 19.04 |
| New standard | 8 | 9 | 2 | 18.92 |
| New standard, level margin paused around the change | 6 | 10 | 4 | 19.13 |
| New standard with `--stack-seen` | 6 | 10 | 3 | 19.15 |
| Old standard | 3 | 12 | 4 | 19.26 |
| Old standard, trying reseeded | 7 | 3 | 6 | 19.09 |

Six, like the other two changes tried, and within the spread chance alone gives these hours (the old standard
flown twice: 3 and 7). Not a fix; it stays off. Three rules aimed at the change have now come out the same, which
says the change hours' losses are not reached by a rule in the safety check or the look-ahead.
