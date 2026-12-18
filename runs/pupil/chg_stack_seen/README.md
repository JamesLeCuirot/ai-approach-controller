# The 32 change hours with the new standard and the stack rule `--stack-seen` (18 December 2026)

The 32 change hours (seeds 9505 and 9705) flown with the standard on `main` (425ce51: the level margin of 300 ft and
the departure band) and the safety check's `--stack-seen` (by a stack a level is judged on what is seen: an aircraft
taken out of a hold in the last two minutes still counts as at that stack, and one changing height goes on no faster
than it is seen to). Change hour 3's loss (`../stocktake_17dec/margin_band`) was one aircraft climbed to the level of a
stack another had just left. `fly.sh` is the script as run, from a frozen copy of 425ce51.

| 32 change hours | New standard with `--stack-seen` | New standard | Old standard |
| --- | --- | --- | --- |
| Losses of separation | 6 | 8 | 3 |
| Go-arounds | 10 | 9 | 12 |
| Pairs inside the spacing | 3 | 2 | 4 |
| Minutes per arrival | 19.15 | 18.92 | 19.26 |

No fix: 6, as with the margin paused around the change (`../chg_margin_paused`). Its losses fell in hours that had none
in either standard (9505 hours 7, 8, 13). It stays off.
