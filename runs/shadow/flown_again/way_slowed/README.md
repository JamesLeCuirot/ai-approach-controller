# The slowed way straight in on the six recorded hours that land on 08R (5 December 2026)

Work in progress (branch `wip/way-in-managed`). Each hour flown again with the three options and every safeguard, and
`--way-slowed` as well: `bash runs/shadow/flown_again/way_slowed/fly.sh <hours>`. Beside each is the same hour without
`--way-slowed`, on branch `wip/all`: `runs/shadow/flown_again/<hour>_three_options_safeguards.json`.

| Hour | Without | With `--way-slowed` | Ways in tried | Made |
| --- | --- | --- | --- | --- |
| 2026-11-28T1605 | 15.05 min, no go-around | 15.65, one go-around | 11 | 1 |
| 2026-12-04T1519 | 16.43 | 16.64 | 16 | 1 |
| 2026-11-27T1411 | 16.61 | 16.61 | 14 | 0 |
| 2026-11-25T1708 | 16.95 | 16.95 | 3 | 0 |
| 2026-12-05T1004 | 16.37 | 16.37 | 9 | 0 |
| 2026-12-05T1154 | 15.66 | 15.66 | 5 | 0 |

No losses of separation and no gaps inside the minimum either way. Over the 96 aircraft the real controllers also
landed: 16.33 minutes with it against 16.21 without (the real controllers: 15.43). Two aircraft were brought in at 58
looks, so this is not a gain. The go-around was another aircraft's, on the network's own approach, unstable at
1,000 ft by 1 kt, in an hour that had gone differently after the first way in.

Each hour's `ways_in` lists every way tried, how it came out and what trouble the copies showed. The aircraft itself
went around, with the first set of crews, in the copies of 42 of 48 ways tried as they were and of 29 of 51 tried
slowed. No way steeper than
335 ft for each NM was made (39 of the 58 looks).

`tools/` holds the scripts this was found with (run from the repository's root with `PYTHONPATH=.`):

- `where.py`: where the three options with the safeguards are still slower than the real controllers, by runway and
  by where the aircraft was handed over.
- `real_profiles.py`, `real_rates.py`: how the real arrivals flew on the four recorded hours that kept their real
  tracks: height and speed against miles to go, and the rate of descent from 7,000 to 3,500 ft.
- `force_way.py`: an hour flown again with one way in forced, and that aircraft's flight written out.
- `way_lab.py`: one look for a way in, each way tried with many sets of crews, and what became of the aircraft in
  every copy.
- `timeline.py`: an aircraft's events in a saved session.
