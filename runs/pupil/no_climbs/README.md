# The hard hours with no arrival told to climb (6 December 2026)

Work in progress (branch `wip/no-climbs`; the code is also on `wip/together`). `--no-climbs`: the network gives no
level more than 300 ft above where an aircraft is, and trying tries none; a descent stopped at the level just above
is still given, and an aircraft below 2,700 ft may still be climbed. Off unless asked for. Why it was tried: real
controllers all but never climb an arrival (12 climbs of 800 ft or more from 2,500 ft or above among 16,000 real
arrivals on the 46 training days), the network does it for about one arrival in six of a hard hour, and a climb is
in several losses of separation traced.

Flown by the network kept, trying before it speaks, nothing else changed:
`bash runs/pupil/no_climbs/fly.sh <hours>` (`hard_hour_<n>_no_climbs[_other_draws].csv`), and with the first round's
safeguards as well (`--level-margin 300 --catch-up 300`): `bash runs/pupil/no_climbs/fly_with_safeguards.sh <hours>`
(`hard_hour_<n>_no_climbs_safeguards[_other_draws].csv`). Both sets were stopped early: the answer was clear and
the machine was needed.

| Hard hours | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Five hours (4; 1, 2, 3, 10 other draws), as it stands | 182 | 4 | 0 | 8 | 21.26 |
| The same five, with no climbs | 182 | 3 | 2 | 6 | 21.89 |
| Three hours (9; 0, 2 other draws), the safeguards alone | 101 | 1 | 1 | 2 | 19.29 |
| The same three, the safeguards and no climbs | 101 | 1 | 1 | 0 | 19.19 |

Not a gain. Read from the flights' saved steps, the losses with no climbs were a catch-up from above, two aircraft
of one stack stepped down together, and two that the option itself let through: an arrival handed over at 13,000 ft
and sent to hold at TIMBA where an aircraft was holding at 13,000 ft, and (with the safeguards) two aircraft at
3,000 ft, one taken out of a hold on a heading and one going direct to TIMBA, that met head-on. As it stands the
network or trying sends one of such a pair up a thousand feet. Real controllers do not climb arrivals because they
do not get into these places; the network does, and a climb is its way out of them. The option stays off.
