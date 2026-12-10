# Avoiding action (fly --avoid, off; 10 December 2026, being measured)

`SafetyCheck.avoiding_action`: a loss of separation the safety check's look-ahead has coming within 90 s on what
the aircraft have been told is acted on, as a controller does on a short-term conflict alert: the aircraft coming
down onto the other stopped 1,000 ft above it (or the one climbing, 1,000 ft below; not an aircraft cleared for the
approach, which takes the glide path whatever it is told), else a turn of 30 or 60 degrees, the first that clears
the pair without bringing it a loss sooner with any other. Pairs both on the localiser and pairs in one stack are
left alone. Built for stage 3's own losses (the user's choice of 9 December): both losses of the 120 test hours were
built into what two aircraft had been told, and nothing acted on them.

All in the decided setup, the trial-world network with its pair and the emergency look, the stall guard at 5
minutes, b00552f:

| | Landed | Losses of separation | Go-arounds | Pairs inside the spacing | Minutes per arrival | Avoiding actions |
| --- | --- | --- | --- | --- | --- | --- |
| Eight busiest hours, alone (no trying), without (`busiest8/alone_base_*`) | 202 | 17 (5 with a departure) | 5 | 23 | 18.26 | |
| Eight busiest hours, alone, with (`busiest8/alone_avoid_*`) | 202 | 16 (3) | 9 | 23 | 18.62 | 237 |
| Eight busiest hours, trying, without (`../stall_guard/practice48`) | 202 | 0 | 0 | 1 | 18.36 | |
| Eight busiest hours, trying, with (`busiest8/practice_*`) | 202 | 0 | 0 | 3 | 18.40 | 121 |
| 12 hard hours, trying, without (`hard/base_hard_*`) | 397 | 5 | 0 | 10 | 21.25 | |
| 12 hard hours, trying, with (`hard/avoid_hard_*`) | 397 | 3 | 4 | 14 | 21.16 | 750 |

Alone, its first form told aircraft cleared for the approach to hold a level above one ahead on the final, which
the glide path then took them down through (four losses in session 35); it now only turns them. With trying, on the
hard hours, two fewer losses in different hours, four more go-arounds and four more pairs inside the spacing:
twelve hours cannot tell that from chance. Being traced.
