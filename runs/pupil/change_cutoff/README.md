# A change of runway with a cutoff (7 December 2026)

The user's decision of 7 December: at a change of runway, the last aircraft to land on the old runway is chosen
while the aircraft are still being vectored, not on the final; everything after it goes to the other end
(`fly --change-cutoff`, off). Five minutes before the change is due, the aircraft that can still land on the old
runway soonest is made the cutoff (`cutoff_of` in `approach/ai/pupil.py`); the old runway closes a minute after it
has landed (or at the latest five minutes after the change was due), and from the moment it is chosen the networks
see that closure.

The eight busiest practice sessions with the runway in use changed at minute 25, flown by the arrangement of
7 December, trying before it speaks (`fly.sh`, from the frozen worktree `aac-cut-fly`):
`cut_session_<n>_change.csv`, beside `../whole_arrangement/arr_session_<n>_change.csv` (the same without the cutoff).

| Eight sessions, 202 arrivals | Losses of separation | Go-arounds | Approaches broken off | Gone around at the closed runway | Minutes with no landing at the change | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| Without the cutoff | 3 | 10 | 2 | 1 | 12.2 | 21.24 |
| With the cutoff | 5 | 7 | 0 | 1 | 11.6 | 21.69 |

| Session | With the cutoff: losses, go-arounds, minutes | Without: losses, go-arounds, minutes | Old runway closed at (minutes) |
| --- | --- | --- | --- |
| 6 | 0, 1, 26.9 | 2, 6, 28.3 | 27.8 |
| 7 | 0, 0, 18.7 | 0, 0, 18.3 | 25.5 |
| 10 | 0, 1, 21.3 | 0, 1, 19.9 | 24.7 |
| 17 | 3, 0, 20.9 | 1, 1, 22.1 | 23.8 |
| 20 | 0, 0, 19.3 | 0, 0, 21.1 | 21.7 |
| 24 | 0, 0, 17.8 | 0, 0, 18.0 | 24.8 |
| 28 | 0, 0, 17.9 | 0, 0, 18.5 | 23.5 |
| 35 | 2, 5, 28.8 | 0, 2, 22.0 | 31.8 |

The cutoff does what it was for at the runway: no approach broken off, three fewer go-arounds, and session 6, the
worst hour without it (two losses of separation, six go-arounds), flown clean. Its losses come in the reshuffle
after the change. Session 17: half a minute after the change, at WILLO, an aircraft at 8,000 ft told down to
5,000 ft while one holding below it was stepped down from 7,000 ft to 6,000 ft (2.1 NM, 849 ft); six minutes after,
two aircraft on converging headings at 5,000 ft and 4,000 ft both cleared to 3,000 ft (1.5 NM, 894 ft). Session 35:
the old runway stayed open until minute 31.8, waiting for its last aircraft, and the reshuffle after it had five
go-arounds and two losses (the first, half a minute after the switch: two aircraft near TIMBA sent down towards
6,000 ft together, 2.5 NM and 332 ft apart). Eight hours cannot tell three losses from five beyond chance; the
kind is the one seen before (levels at the stacks, descents onto one another), not the change itself.
