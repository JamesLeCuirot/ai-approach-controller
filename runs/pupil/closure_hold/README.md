# The closure hold (16–17 December 2026)

The user's go of 16 December: with the runway closed, area control stops sending arrivals in, as it would in reality,
instead of every arrival being handed over at its time and the stacks overflowing. `APPROACH_CLOSURE_HOLD` (84b4960,
off unless set) is the number of minutes before the runway reopens that the hold ends:

- An arrival due to be handed over from when a closure is told (or begins, if it isn't told) until that many minutes
  before it reopens is held back.
- Those held back are then handed over in turn, one every 90 seconds, where and as they would have been.
- Their minutes are counted from when they were due, so the delay shows in minutes per arrival.
- A change of runway (a closure with a cutoff, or longer than 30 minutes) isn't held for, because the other end is open.

Flown with today's standard (`main` at b858f60) on the fresh closed-runway hours (seed 9401, 16 hours) on the
standard's own draws and on the first reseed's, and on the fresh mixed hours (seed 9301, 32 hours, a closure in about
three in ten). The comparison is the standard's own flights of the same hours and draws (`../noise_and_options/flown`,
`deeper_*` and `deeperr_*`). Ordinary and change hours have no closure it acts on, so they fly as before. The flights
are in `flown/` (`chold` holds until the runway reopens, `chold5` until five minutes before; `r` is the reseeded draws),
`levels_tally.py` totals them, and `fly_closure_hold.sh` and `fly_closure_hold_5.sh` are the scripts as run.

| 32 closed-runway hours (16 on each draw) | Losses of separation | Go-arounds | Pairs inside the spacing | Landed of 726 | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Today's standard | 18 (3 + 15) | 21 | 21 | 710 | 22.40 |
| Held until it reopens | 8 (2 + 6) | 24 | 15 | 726 | 24.77 |
| Held until five minutes before it reopens | 7 (1 + 6) | 16 | 9 | 721 | 22.90 |

| 32 mixed hours | Losses of separation | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- |
| Today's standard | 3 | 13 | 4 | 18.58 |
| Held until it reopens | 2 | 15 | 5 | 18.85 |
| Held until five minutes before it reopens | 2 | 14 | 5 | 18.69 |

Losses of separation of every kind (between arrivals, with departures, with other traffic).

**What it does.** The stacks no longer overflow. The worst closed hour (hour 1, 33 arrivals and a long closure) had
0 and 9 losses on the standard's two draws. With the five-minute hold it had 0 and 2, and landed 33 and 30 of its 33
against 28 and 22. Hour by hour on the closed hours, the five-minute hold had fewer losses than the standard in 6 hours
and more in 2. Outside the cascade hour, it's 5 losses against 9.

**Five minutes before, rather than at, reopening.** Handing the held arrivals over five minutes before the runway
reopens lets them reach the final as it opens, not ten minutes after it. That costs half a minute per arrival on the
closed hours, against nearly two and a half for holding until it reopens, and it had fewer go-arounds and fewer pairs inside
the spacing. On the reseeded draws 5 aircraft were still flying when their hours ended, against 11 for the standard and none
when held until it reopens.

**What it doesn't change.** The network and its safety check are as they were. This is the simulated world doing what
area control does. Making it standard changes the world every closed-runway result is flown in, so it's the user's
decision.
