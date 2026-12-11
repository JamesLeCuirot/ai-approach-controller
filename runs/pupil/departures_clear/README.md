# The climb-out check on the 48 practice hours (11 December 2026)

`fly --departures-clear` (off unless asked for): the tower releases a departure only while no arrival that is not on
this runway's approach is low over its climb-out (to 10 NM beyond the threshold, within 2.5 NM of the centreline,
below 5,000 ft). Built for the change of runway (`../change_carry`), where an aircraft that had been on the old
runway's final was vectored on the new climb-out and the first departure climbed into it.

The 48 practice hours in the decided setup (the trial-world network trying, the pair, departures, the departure
controller, the other traffic, turns away from traffic, the trial world, from handover, the stall guard at 5 minutes)
with the check on (`practice48/`, `fly48.sh`), against the same without it (`../stall_guard/practice48`):

| 48 practice hours, 753 arrivals, 875 departures | Losses of separation | With departures | With other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| Without the check | 0 | 0 | 0 | 1 | 1 | 17.08 |
| With the check | 0 | 0 | 0 | 1 | 1 | 17.08 |

Forty-four hours came out the same in every column. In four the departures waited a little more or less (session 3,
1.33 minutes on average against 1.68, and 0.1 minute an arrival quicker; sessions 19, 36 and 38 within a third of a
minute), and nothing else changed. On ordinary traffic an arrival is seldom low over the climb-out, so the check
seldom holds a departure: it does no harm here.
