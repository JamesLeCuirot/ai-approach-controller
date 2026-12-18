# The stocktake's surprise hours with the level margin and the departure band (18 December 2026)

The 64 fresh surprise hours of `..` (closed runway 9501, landing rate 9502, emergency 9503, change of runway at minute
25 9505; 16 hours each, never used to choose anything) flown with the safety check's level margin of 300 ft and its
departure band (`APPROACH_DEP_BAND=1`), from a frozen copy of ecc0e42. `fly.sh` is the script as run. Against the
standard's flights of the same hours (`..`, 31781e2; it differs from the standard now only in handing over clear of
storm cells, which these hours do not have):

| 16 hours each | Losses of separation | Go-arounds | Pairs inside the spacing | Minutes per arrival | Landed |
| --- | --- | --- | --- | --- | --- |
| Closed runway | 3 (hours 1, 5, 10) against 3 (5, 10, 11) | 8 against 12 | 3 against 1 | 21.89 against 21.98 | 293 of 295 against 295 |
| Landing rate | 0 against 2 (9, 11) | 2 against 1 | 5 against 6 | 19.57 against 19.64 | 321 of 322 against 322 |
| Emergency | 0 against 1 (14) | 0 against 0 | 4 against 2 | 17.78 against 17.89 | 318 against 318 |
| Change of runway | 5 (0, 3, 12, 15) against 2 (12, 15) | 7 against 7 | 0 against 1 | 19.08 against 19.58 | 326 against 326 |
| All 64 | 8 against 8 | 17 against 20 | 12 against 10 | 19.54 against 19.73 | 1,258 of 1,261 against 1,261 |

Level over all, with fewer go-arounds and a little quicker, but worse on the change of runway, and three arrivals not
landed by the end of their hour: two in closed-runway hour 7 (30 arrivals, 27 held back by area control while the
runway was shut; 36.2 minutes per arrival against 33.0, with 255 instructions kept back against 185) and one in a
landing-rate hour.

The losses in change hour 0 (`story_change_0.txt`, flown again with every position kept by `trace.sh`; it came out as
recorded) are one encounter counted twice, a pair hovering at 2.9 NM. Two arrivals were converging at 6,000 ft after
the change. The descent that would have parted them was kept back twice, and let through 20 seconds later; the other
was then sent down too, and they met 650 ft apart at 2.9 NM. It was the safety check's ordinary test that kept the
descent back (the loss would have come sooner with it), not the margin, whose reason reads differently. (Corrected on
18 December: this was first put down to the margin.) The standard's flight of the hour went differently well before
this. Change hour 3's loss began just before the change: one aircraft taken out of the WILLO hold at 7,000 ft and
turned back towards it, another told to hold there and climbed to 7,000 ft ten miles off; they met 176 ft apart just
after the change. The margin, which only judges two aircraft both changing height, did not come into it. Change hour
12 came out exactly as the standard's.

**Sixteen new change hours** (`../../chg_new`, seed 9705, never flown before) bore the change of runway out: 3 losses
with the margin and the band (hours 3, 6, 12) against 1 with the standard (hour 7). Over the 32 change hours, 8
against 3. Why is not yet known.
