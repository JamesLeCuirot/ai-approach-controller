# The twelve hard hours with crews that come down as their distance asks (6 December 2026)

Work in progress (branch `wip/descents-needed`). A trial of a change to the simulated world: `--pressed needed`
(`approach.sim.world.PRESSED`; the live hours in it are in
[`runs/shadow/flown_again/pressed_needed`](../../shadow/flown_again/pressed_needed/)). The standard simulated world is
the user's to decide; nothing here changes it.

The twelve hard hours flown in that world by the network kept, trying before it speaks as it stands, with no option
and no safeguard, on both sets of draws: `bash runs/pupil/pressed_needed/fly.sh`
(`hard_hour_<n>_as_it_stands[_other_draws].csv`). Beside them the records of the same hours with crews as they are
drawn now (`../hard_hours_12_first_hard_hours_pass_trying.csv`, `../hard_hours_12_network_kept_trying_other_draws.csv`):
`python runs/pupil/pressed_needed/tally.py` sets them side by side, hour by hour.

| Twenty-four hard hours, 804 arrivals | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | Instructions kept back |
| --- | --- | --- | --- | --- | --- | --- |
| Crews as drawn | 804 | 4 | 4 | 24 | 20.15 | 1,104 |
| Crews as needed | 802 | 4 | 2 | 10 | 20.16 | 1,112 |

The trial world is slower in 10 of the 24 hours and quicker in 14. On the hard hours the change to the world is level
for the network as it stands: the same losses of separation and the same minutes, two go-arounds fewer, fewer than
half the gaps inside the minimum, and two aircraft not landed when their hours ended. None of these differences is
beyond what another set of draws does to the same hours.

The four losses of separation in the trial world are in hours 5 and 9 on the first draws and hours 0 and 5 on the
other draws. With crews as drawn the four are in hour 4 on the first draws and hours 1, 2 and 3 on the other draws:
no hour has a loss in both worlds.
