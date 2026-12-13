# The level margin on fresh hours (13 December 2026)

**What.** The safeguards of 6 December (`--level-margin 300 --catch-up 300`: pairs near a stack judged by height alone
within 10 NM, no level that brings an aircraft closer than it would be, a route to a fix checked, and the catch-up in
trying's copies), flown in the standard of 12 December with the hold area off (`fly_margin.sh`, from c69fbab), on the
hold area's first fresh hours: the closed-runway set (seed 9401) and the first change set (seed 9305). Each hour is set
against the standard and the hold area on the same hour (records in `flown/`; the other two in `../hold_area/round1`
and the standard's own records named there).

**Stopped after 24 of 48 hours.** Closed-runway hour 1 jammed: 1,973 of the 2,947 instructions the network gave were
kept back, nine aircraft had not landed by the end, and 13 losses of separation were scored, against 3 for the
standard and none for the hold area. With that hour the margin could no longer come out ahead, and the machine was
wanted elsewhere.

| 24 fresh hours | Losses of separation, every kind | Go-arounds | Pairs inside the spacing | Landed | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Closed runway (7 hours), standard | 4 | 5 | 5 | 151 | 24.11 |
| Closed runway, hold area | 0 | 4 | 3 | 154 | 23.54 |
| Closed runway, level margin | 13 | 6 | 4 | 150 | 24.44 |
| Change of runway (17 hours), standard | 4 | 6 | 1 | 310 | 19.53 |
| Change of runway, hold area | 5 | 5 | 2 | 310 | 20.66 |
| Change of runway, level margin | 3 | 5 | 2 | 310 | 20.38 |

Without hour 1 the margin is level with the other two, and slower than the standard. It stays off; the hold area
(standard from 13 December) does the part of it that helps, with no instruction kept back for a pair that is only
near a stack.
