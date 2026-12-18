# The 32 change hours with the level margin paused around the change (18 December 2026)

The stocktake's 16 change hours (seed 9505) and the 16 new ones (seed 9705, `../chg_new`) flown with the level margin
(300 ft) and the departure band, the margin paused from when the cutoff is chosen (five minutes before the change's
time) until 10 minutes after the change (`APPROACH_MARGIN_CHANGE_MIN=10`, 4ac0305), from a frozen copy of 4ac0305.
`fly.sh` is the script as run; a container restart stopped it with one hour left, which was flown again.

| 32 change hours | Margin paused around the change | Margin always on | Standard |
| --- | --- | --- | --- |
| Losses of separation | 6 | 8 | 3 |
| Go-arounds | 10 | 9 | 12 |
| Pairs inside the spacing | 4 | 2 | 4 |
| Minutes per arrival | 19.13 | 18.92 | 19.26 |

Pausing the margin through the change does not bring the change hours back to the standard. The hours with a loss are
mostly different ones each way (paused: 9505 hours 0, 1, 12, 14 and 9705 hour 11), which is what an hour flown a
little differently does, so the difference on 32 change hours may be chance as much as the margin. The option stays
in the code, off.
