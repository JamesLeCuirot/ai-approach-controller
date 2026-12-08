# Stage 3: the network flying every arrival from its handover (8 December 2026)

All 48 practice sessions, the network kept, trying before it speaks with the turns away from traffic, with
departures, the departure controller and the other traffic, and `--from-handover` (`fly.sh`, from `wip/stack-order`
at 2b8b29f): the session is handed to the network as soon as there is an arrival in it. Before, it was handed over
when the first arrival came within reach (downwind, base or cleared), and the planner flew the arrivals alone until
then: a median of 5 minutes into a practice session, and 40 in session 26. Practice session 41's loss of separation
with the other traffic came in that time.

| 48 practice sessions, 753 arrivals | Losses of separation between arrivals | with a departure | with other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival | Departures' wait | Departures held |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The planner flying the opening (`../traffic_turns`) | 0 | 0 | 1 | 4 | 4 | 16.87 | 1.37 | 55, 177 minutes |
| The network from handover (`fh_session_<n>.csv`) | 0 | 0 | 0 | 2 | 1 | 16.96 | 1.34 | 56, 168 minutes |

(Departures' wait: minutes on average beyond when they really took off, over the 876 departures; the release rules
alone, with the real arrivals, give 0.68: `scripts/release_check.py`.)

The go-arounds were in sessions 6 and 45, the pair inside the spacing in session 17: EZY42AP (A319) 2.8 NM behind EZY58CN (A320) as it landed, where the spacing is 3 NM (flown again with each landing's gap printed; the same flight). Not a loss of separation, which on the final within 10 NM of the runway is under 2.5 NM. Trying's copies showed it coming, and slowing either on the final did not open it. Session 41's loss of separation
with the other traffic did not happen: the network, flying EZY86HC from its handover, did not bring it down beside
BAW2LJ. Most sessions came out within a few tenths of a minute an arrival either way; session 35 was 2.7 minutes an
arrival slower (the stacks fuller from twenty minutes in) and session 45 1.7.
