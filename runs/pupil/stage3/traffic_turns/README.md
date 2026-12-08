# Trying turns an aircraft away from traffic (fly --traffic-turns), 8 December 2026

The two losses of separation with the other traffic on the 48 practice sessions (the network kept, trying before
it speaks, with departures, the departure controller and the other traffic: `../practice48`) were both an arrival
on its way to its stack coming down through a Heathrow departure climbing north-west of the field. For an aircraft
going direct to its stack, all trying had to try was its descent stopped at the thousand above or below, and an
aircraft climbing through every level is not cleared that way. With `--traffic-turns`, an aircraft a copy shows
losing separation with a departure or the other traffic is also tried on turns of 30 and 60 degrees either way
from its track, held while the copies fly, whatever it was doing.

Flown on the two sessions with those losses (15, 41) and the eight busiest (`fly.sh`, from the frozen worktree
`aac-turn-fly`), beside the same flights without it:

| Ten sessions, 252 arrivals | Losses of separation between arrivals | with a departure | with other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| Without the turns | 0 | 0 | 2 | 2 | 3 | 18.11 |
| With the turns | 0 | 0 | 1 | 2 | 4 | 18.05 |

Session 15: a turn of 60 degrees made 54 minutes in, and the loss with the traffic gone (15.6 minutes an arrival
against 15.7). Session 41: unchanged; its loss is marginal (3.0 NM and 997 ft at the nearest ten-second step) and
no copy showed it, so there was nothing to try. Six of the eight busiest came out the same to the figure; session
10 was 0.9 minutes an arrival quicker, session 17 0.3 slower. Off unless asked for.

**All 48 practice sessions** (the other 38 flown the same way):

| 48 practice sessions, 753 arrivals | Losses of separation between arrivals | with a departure | with other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival | Departures held |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Without the turns (`../practice48/kept_session_<n>.csv`) | 0 | 0 | 2 | 3 | 3 | 16.77 | 60, 185 minutes |
| With the turns | 0 | 0 | 1 | 4 | 4 | 16.87 | 55, 177 minutes |

The turns changed 18 of the 48 sessions (a change tried in a copy changes what follows), a tenth of a minute an
arrival dearer over all of them.

Session 41's loss with the other traffic, left by the turns, came before the network had been given any aircraft
(990 seconds into the session; trying's first look at 1,020): the planner, alone until then, had brought EZY86HC
down to 11,000 ft beside BAW2LJ (Heathrow-bound, coming down through 10,000 ft), which had appeared in the world
86 seconds earlier (the other traffic is saved within 10 NM of the radar manoeuvring areas). The real controllers
kept EZY86HC at 15,000 ft there. With the turns, the network had no loss of separation of its own in the 48.
