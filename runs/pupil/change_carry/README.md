# A change of runway: the reset traced, and three fixes (10 December 2026)

The change hours in the decided setup: the trial-world network trying (`pupil_64_trial.pt`, with
`pupil_54_surprises_no_weather.pt` as its pair outside changes and emergencies), Gatwick's departures, the departure
controller, the other traffic, turns away from traffic, the trial world, from handover, the stall guard at 5 minutes,
and a change of runway at minute 25 (`--change 25`). Each flight kept with `scripts/keep_flight_deps.py`; the losses
sorted with `scripts/loss_kinds.py`.

## What the traces showed

In four of the eight busiest change hours as they stand (sessions 35, 17, 20 and 6), seven losses of separation.
Three came from the way the simulator made the change: every aircraft in the air was handed over again as if new, with
nothing it had been told (`after_change`), so aircraft low near the airfield were sent to the stacks as new arrivals.
In session 6 two were sent to hold at WILLO at 2,900 and 3,000 ft and met there; in session 17 two were climbed back
up towards 6,000 ft and FL70, into each other and into an aircraft holding at FL70, two minutes after the change. The
other four were the ordinary kinds: three catch-ups with both aircraft descending, and one aircraft on the glide path
coming down onto a vectored one at 3,000 ft.

## The fixes (all off unless asked for)

- `fly --change-carry`: every aircraft flies on through the change as it was: its crew, the time it was handed over
  and what it had been told carry over (one cleared for the old runway's approach comes on its track at its level),
  and so does the network's record of what it told each, its headings turned to the new runway's frame
  (`World.carry_on`, `carried_on`, `told_on`).
- `fly --change-cutoff` (built 7 December, the user's decision): the last aircraft for the old runway is chosen
  while the aircraft are still being vectored, and the runway changes once it has landed.
- `fly --departures-clear`: the tower releases a departure only while no arrival that is not on this runway's
  approach is low over its climb-out (to 10 NM beyond the threshold, within 2.5 NM of the centreline, below 5,000 ft).
  In session 10 an aircraft that had been on the old runway's final was vectored at 2,600 ft 6 NM out on the new
  climb-out, and the first departure was released a second after the change and climbed into it.

A loss of separation going on at the moment of the change was counted twice, once in each part of the session; that
is fixed (both the environment's running count and the scoring now carry the pairs in a loss over the change). The
running count also counts an encounter again when its gap flickers about the limit between its two-second checks;
the losses below are the scored ones, from the four-second radar frames, which differ from the running count in one
hour (session 6 with the cutoff and the carry-over: 4 counted, 2 scored).

## Results

The eight busiest change hours (sessions 6, 7, 10, 17, 20, 24, 28 and 35; 202 arrivals):

| Arm | Losses of separation | With departures | With other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival | Stall guard |
| --- | --- | --- | --- | --- | --- | --- | --- |
| As it stands (`../avoid/change_v2/base_change_*`) | 7 | 1 | 0 | 14 | 4 | 22.45 | 2 |
| Carry-over (`carry_*`) | 6 | 1 | 0 | 14 | 8 | 22.94 | 1 |
| Cutoff (`cut_*`) | 4 | 1 | 0 | 4 | 3 | 22.34 | 3 |
| Carry-over and cutoff (`cutcarry_*`) | 7 | 1 | 1 | 4 | 1 | 21.11 | 1 |
| Carry-over, cutoff and climb-out check (`cutcarrydc_*`) | 7 | 0 | 1 | 3 | 1 | 20.97 | 1 |
| Cutoff and climb-out check (`cutdc_*`) | 4 | 0 | 0 | 4 | 3 | 22.46 | 3 |

The next eight busiest practice hours with a change at minute 25 (sessions 45, 38, 21, 5, 4, 2, 46 and 43; 161
arrivals):

| Arm | Losses of separation | With departures | With other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| As it stands (`base2_*`) | 1 | 0 | 0 | 2 | 0 | 18.65 |
| Cutoff and climb-out check (`cutdc_*`) | 1 | 0 | 0 | 0 | 0 | 18.67 |

Over all 16 hours, the cutoff and climb-out check against the change as it stands: 5 losses of separation against 8,
none with a departure against 1, 4 go-arounds against 16, 3 pairs inside the spacing against 4, at the same minutes
per arrival (20.78 against 20.77).

The check hour (`base_change_17`, flown without any of the options on the new code) equals its record.

## What it means

The cutoff does what it was for at the runway: go-arounds from 16 to 4, with no approach broken off at the closed
runway. The climb-out check takes away the one loss with a departure, and does nothing on the hours where no arrival
is over the climb-out. The losses left with both are of the ordinary kinds: in session 6 an aircraft climbing into one
holding at FL90 at WILLO just as the change was made; in session 28 one descending onto one level at 6,000 ft six
minutes after; in session 17 a catch-up near WILLO 23 minutes after; in session 35 a catch-up before the change; in
session 46 one descending onto one level at 6,000 ft at the change. Five against eight over 16 hours is within what
chance gives.

The carry-over takes away the losses that came from the reset itself, but the network then re-plans abruptly at the
change on its own (session 6: it sent both low aircraft to hold at WILLO anyway, and took an aircraft holding at FL100
straight down to 3,000 ft with an expedite through one at FL90), and over the eight hours it is no better with the
cutoff than without. It stays off.

Session 17 with the cutoff and without the carry-over is slow for the arrivals (30.6 minutes per arrival against
20.3): after the change it lands them a median 135 s apart instead of about 80, and six held 11 to 16 minutes (the
stall guard brought two in). But it lets the departures go: all 11 went, waiting 1.1 minutes on average, where the
change as it stands left 4 of 12 still waiting at the end of the hour, 11.8 minutes on average and 29 at the most. It
is the network leaving gaps for the departures, not a stall.
