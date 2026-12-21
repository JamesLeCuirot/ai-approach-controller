# Trying's margin at the join of the final (21 December 2026)

The close calls on the 120 test hours showed our AI turning aircraft onto the final about 3 NM from another at nearly
the same height, where the real controllers leave more room (`runs/pupil/yardstick`). Trying already has an option for
this: `--margin`, under which a pair in one of its copies that comes within the margin of a loss of separation, and is
closing, counts as a loss (`_near` in `approach/ai/pupil.py`). At 0.4 NM that is 3.3 NM, the close-call band. Pairs that
are both on the localiser are left to the landing spacing, as before.

Flown from a frozen copy of 73ca53e (the standard of 18 December, close calls counted), `--margin 0.4` against the
standard on the same hours (`fly.sh`, `noharm.sh`):

- the 48 practice hours (`p_*`), both ways;
- the 32 change hours (`s9505_*`, `s9705_*`), the margin here and the standard's from `runs/pupil/yardstick/std`;
- 16 hours each with a closed runway, a landing rate, an emergency and storms (`closed_*`, `rate_*`, `emergency_*`,
  `storms_*`), both ways.

Every hour the standard flew came out exactly as in its earlier records (`margin_band_practice48`,
`stocktake_17dec/margin_band`, `storms100/margin_band`, `yardstick/std`). `python runs/pupil/join_margin/check.py`
gives the figures below.

| Hours | Losses of separation | Close calls | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| 48 practice | 1 / 1 | 5 / 22 | 1 / 0 | 1 / 0 | 17.15 / 17.16 |
| 32 change of runway | 6 / 8 | 14 / 40 | 9 / 9 | 4 / 2 | 19.10 / 18.92 |
| 16 closed runway | 4 / 3 | 6 / 15 | 11 / 8 | 0 / 3 | 22.42 / 21.89 |
| 16 landing rate | 0 / 0 | 6 / 8 | 3 / 2 | 2 / 5 | 20.04 / 19.57 |
| 16 emergency | 1 / 0 | 3 / 14 | 1 / 0 | 5 / 4 | 17.58 / 17.78 |
| 16 storms | 2 / 1 | 2 / 11 | 0 / 2 | 2 / 2 | 17.39 / 17.49 |
| **All 144** | **14 / 13** | **36 / 110** | **25 / 21** | **14 / 16** | **18.66 / 18.53** |

(Margin / standard. Losses are of every kind; minutes per arrival are over every arrival.)

Over the 144 hours the margin takes away two thirds of the close calls (paired t −6.0). Losses of separation, go-arounds
and pairs inside the spacing are level within chance (t +0.3, +0.6 and −0.5), and every arrival landed as before. It
costs about 8 seconds an arrival. On ordinary traffic it costs nothing.
