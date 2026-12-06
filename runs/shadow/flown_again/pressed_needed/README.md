# The thirteen recorded live hours flown again with crews that come down as their distance asks (6 December 2026)

Work in progress (branch `wip/descents-needed`). A trial of a change to the simulated world: `--pressed needed`
(`approach.sim.world.PRESSED`): a crew that has been cleared for the approach or told to expedite, and whose track
meets the final approach line ahead, comes down as fast as its distance asks, up to what real crews short of distance
reach (`data/real/egkk/response.json`, `descent.pressed_by_height_ft`, measured on the 46 training days). The standard
simulated world is the user's to decide; nothing here changes it.

Each hour flown three ways in that world: `bash runs/shadow/flown_again/pressed_needed/fly.sh <hours>`

- `<hour>_as_it_stands.json`: the network as it stands (no option, no safeguard);
- `<hour>_package.json`: with the three options and every safeguard;
- `<hour>_way_slowed.json`: the same with the way straight in tried slowed too, and room made (`--way-slowed`).

Beside them, on branch `wip/all`, the same hours with crews as they are drawn now:
`runs/shadow/flown_again/<hour>_as_it_stands.json` and `<hour>_three_options_safeguards.json`.

Minutes per arrival over the 210 aircraft the real controllers also landed (95 on 08R, 115 on 26L):

| | All | 08R | 26L | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Brought straight in |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The real controllers | 15.48 | 15.41 | 15.53 | | | | | |
| Crews as drawn: the network as it stands | 16.48 | 16.86 | 16.16 | 212 of 213 | 0 | 2 | 0 | 0 |
| Crews as drawn: the three options and the safeguards | 16.02 | 16.18 | 15.89 | 213 | 0 | 0 | 0 | 3 |
| Crews as needed: the network as it stands | 16.53 | 16.85 | 16.27 | 213 | 0 | 0 | 0 | 0 |
| Crews as needed: the three options and the safeguards | 15.92 | 16.02 | 15.84 | 213 | 0 | 0 | 0 | 7 |
| Crews as needed: with `--way-slowed` as well | 15.80 | 15.74 | 15.86 | 213 | 0 | 0 | 0 | 17 |

No loss of separation, go-around or gap inside the minimum in any of the 39 flights in the trial world. The gain of
`--way-slowed` is on 08R (16.02 to 15.74, six hours); on 26L it changes next to nothing. Thirteen hours cannot show
a tenth or two of a minute beyond chance, and a change to the simulated world moves every other result too: the
practice sessions and the hard hours have not been flown in it.
