# Runway changes with the standard of 21 December, judged by close calls

The 32 change hours (seeds 9505 and 9705, a change of runway at minute 25) flown with three options on top of the
standard of 21 December (trying's margin of 0.4 NM), from a frozen copy of 3ab2292 (`fly.sh`). Each is set beside the
standard's own flights of the same hours (`runs/pupil/join_margin/margin/s*`). `python runs/pupil/change_options_21dec/check.py`
gives the figures.

| 32 change hours | Losses of separation | Close calls (3.3 NM) | Within 4 NM | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| The standard | 6 | 14 | 138 | 9 | 4 | 19.10 |
| `--stack-seen` | 5 | 15 | 106 | 8 | 2 | 19.24 |
| Four sets of crews (`--draws 4`) | 3 | 13 | 117 | 8 | 7 | 19.43 |
| Trying's margin 0.6 NM (`--margin 0.6`) | 8 | 18 | 110 | 10 | 5 | 19.30 |

None of the three takes away close calls at 3.3 NM, and none changes losses of separation beyond chance. Each trims the
pairs a little further out, within 4 NM, at a small cost in time. The wider margin is worse than the standard's on the
tight band. All three stay off.
