# Carry-over through a change of runway, on fresh hours (12 December 2026)

Round 1 (`../round1`) showed the standard's weakest surprise on hours it was not chosen on: a change of runway, 9
losses of separation of every kind in 16 training-day hours. Those five hours flown again with every position kept
(`trace_change.sh`, records in `traced/`; each came out exactly as in round 1): 3 of the losses came within two
minutes of the change, when every aircraft is handed over afresh and the network plans them all again at once (two
in one hour at the WILLO stack, an aircraft descending through one holding at 8,000 ft and on onto one at 7,000 ft),
and the others 6 to 30 minutes after it, 2 of them with departures.

`fly --change-carry` (built on 10 December, off) carries each aircraft's instructions through the change instead.
On the eight busiest practice hours with a change it had 8 losses of separation of every kind against 4 for the
current setup, but those hours have chosen between many setups and favour the standard. So it was flown on fresh
hours, training days never used to choose anything: round 1's 16 change hours (seed 9302; the standard's flights are
round 1's own) and 32 more (seed 9305), the standard and carry-over each (`fly_set1.sh`, `fly_set2.sh`).

| Fresh hours with a change of runway | Arrivals | Losses of separation, every kind (between arrivals / with departures / with other traffic) | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Set 1 (16 hours), the standard | 293 | 9 (6 / 2 / 1) | 5 | 5 | 19.25 |
| Set 1, carry-over | 293 | 2 (1 / 1 / 0) | 5 | 2 | 19.38 |
| Set 2 (32 hours), the standard | 606 | 18 (17 / 1 / 0) | 14 | 9 | 20.40 |
| Set 2, carry-over | 606 | 11 (11 / 0 / 0) | 11 | 9 | 20.09 |
| All 48 hours, the standard | 899 | 27 | 19 | 14 | 20.02 |
| All 48 hours, carry-over | 899 | 13 | 16 | 11 | 19.86 |

Carry-over had fewer losses of separation in 13 of the 48 hours and more in 4. Flipping the sign of each hour's
difference at random gives a difference as large as 27 against 13 about 2% of the time, so it is unlikely to be
chance. Every aircraft landed both ways. It acts only at a change of runway, so no other hour flies any differently.
The user's to decide.

**The user's decision of 12 December: carry-over is standard** (b5f3cd6: `fly --change-carry` on unless told
`--no-change-carry`; the whole suite, 245 tests, and both check flights equal to their records).

**What is left with carry-over.** Its 7 hours of set 2 that lost separation, flown again with every position kept
(`trace_change_carry.sh`, records in `traced_carry/`; each came out as flown): 12 losses, none of them in the two
minutes after the change. 7 involve aircraft holding at a stack: two pairs holding at the same level at the same fix
(WILLO at 9,000 ft in hour 13, TIMBA at 15,000 ft in hour 15), descents and climbs within a stack, a holding aircraft
climbing into one being vectored past. The others are vectored aircraft descending together (hours 1 and 2) and a
go-around climbing into the aircraft behind it before the change (hour 22).

**One level to one aircraft in a stack, with carry-over** (`APPROACH_STACK_LEVELS=1`, off; `fly_levels.sh`, records in
`levels1/`), for the two same-level pairs above, on set 2's 32 hours against carry-over alone: 15 losses of separation
against 11, 9 go-arounds against 11, 2 pairs inside the spacing against 9, 20.88 minutes per arrival against 20.09.
It cleared the hours it was aimed at (13 and 22) and lost separation 7 times in hour 17 (33 arrivals) where carry-over
alone had once. Not a gain; it stays off.

**The surprise network flying through a change** (`fly --surprise-for-changes`, off as standard; `fly_spec.sh`, records
in `specialist/`), the choice of 7 December made again on fresh hours: on set 2's 32 hours with carry-over, 27 losses
of separation of every kind against 11, 11 go-arounds either way, 23.38 minutes per arrival against 20.09; better in 5
hours and worse in 9. The ordinary network stays the one that flies through a change. (A first attempt left out
`--surprise-not-for-changes` only, which changes nothing: the surprise network answers a change only when told
`--surprise-for-changes`.)
