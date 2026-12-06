# The six recorded hours that land on 08R, flown again with crews that come down as their distance asks (6 December 2026)

Work in progress (branch `wip/descents-needed`). A trial of a change to the simulated world: `--pressed needed`
(`approach.sim.world.PRESSED`): a crew that has been cleared for the approach or told to expedite, and whose track
meets the final approach line ahead, comes down as fast as its distance asks, up to what real crews short of distance
reach (`data/real/egkk/response.json`, `descent.pressed_by_height_ft`, measured on the 46 training days). The standard
simulated world is the user's to decide; nothing here changes it.

Each hour flown with the three options and every safeguard: `bash runs/shadow/flown_again/pressed_needed/fly.sh <hours>`

- `<hour>_package.json`: in that world, as the package stands;
- `<hour>_way_slowed.json`: with the way straight in tried slowed too, and room made (`--way-slowed`);
- beside them, on branch `wip/all`, `runs/shadow/flown_again/<hour>_three_options_safeguards.json`: the same package
  with crews as they are drawn now.

Minutes per arrival over the aircraft the real controllers also landed, and the arrivals brought straight in:

| Hour | The real controllers | Crews as drawn | Crews that come down as needed | With `--way-slowed` as well |
| --- | --- | --- | --- | --- |
| 2026-11-28T1605 | 14.05 | 15.06, none | 15.11, none | 14.82, 2 |
| 2026-12-04T1519 | 15.15 | 16.43, none | 15.88, 1 | 15.74, 3 |
| 2026-11-27T1411 | 14.86 | 16.61, none | 16.78, 1 | 15.60, 4 |
| 2026-11-25T1708 | 15.31 | 16.96, none | 16.86, 1 | 16.86, 1 |
| 2026-12-05T1004 | 16.49 | 16.37, none | 16.21, none | 16.38, 2 |
| 2026-12-05T1154 | 16.43 | 15.61, none | 15.41, 1 | 15.41, 1 |
| All six, 96 aircraft | 15.43 | 16.21, none of 59 looks | 16.05, 4 of 59 | 15.78, 13 of 52 |

Every arrival landed in every flight: no loss of separation, no go-around and no gap inside the minimum in any of the
eighteen. Six hours cannot show a few tenths of a minute beyond chance, and a change to the simulated world moves
every other result too: the network as it stands, the practice sessions and the hard hours have not been flown in it.
