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
| 12 hard hours, trying, with the second form (`hard_v2/avoid_hard_*`, 791d62c) | 399 | 2 | 0 | 11 | 21.32 | 511 |
| 48 practice hours, trying, without (`../stall_guard/practice48`) | 753 | 0 | 1 | 1 | 17.08 | |
| 48 practice hours, trying, with the second form (`practice48_v2`) | 753 | 1 | 1 | 4 | 17.05 | 290 |
| Eight busiest change hours, without (`change_v2/base_change_*`) | 202 | 7 (and 1 with a departure) | 14 | 4 | 22.45 | |
| Eight busiest change hours, with the second form (`change_v2/avoid_change_*`) | 202 | 6 (and 2) | 12 | 3 | 22.28 | 490 |

Alone, its first form told aircraft cleared for the approach to hold a level above one ahead on the final, which
the glide path then took them down through (four losses in session 35); it now only turns them. With trying, on the
hard hours, two fewer losses in different hours, four more go-arounds and four more pairs inside the spacing:
twelve hours cannot tell that from chance. Traced, a go-around (hard hour 9) was its own: it turned an aircraft
cleared for the approach off its intercept and traded headings with the network until it passed the runway 9 NM to
the side. The second form (791d62c) leaves aircraft cleared for the approach alone and acts on any one aircraft at
most once in 30 s: on the same 12 hard hours 2 losses of separation against 5 without it (in hours 2 and 3, where
without it they were in 2, 5 and 10), no go-around, a pair more inside the spacing, two more landed before the hours
ran out, about the same minutes an arrival. On the 48 practice hours it lost separation once where without it
nothing did, and the change hours come out level. Traced, the practice loss was its own: it told an aircraft being
cleared for the approach in the same breath to climb back to 4,000 ft, and crews here climb at 400 to 800 ft a
minute where the look-ahead has 1,500; the aircraft joined the final still climbing through the level of one on its
base leg (2.5 NM and 699 ft). The third form (adccd8a) only ever stops a climb or a descent, never climbs an aircraft,
and sees a clearance given in the same breath. On the ten hard hours it finished before being stopped (`hard_v3`), against the
same ten without it and with the second form: 7 losses of separation against 3 and 2, six aircraft not landed by the
hours' ends against none. Six of the seven were in one hour, which jammed: an aircraft told down into the level of
one holding below it in the TIMBA stack, refused twice by the safety check and let through the third time, then the
same pair again and again, and five aircraft still in the air when the hour ran out.

**Where it stands.** No form of it is a clear gain. The second form had fewer losses on the hard hours (2 against 5
over twelve) and none fewer anywhere else (one more on the practice hours, level on the change hours); the third,
which mended the one loss traced to the second, did worse. A rule acting on the safety check's simple look-ahead,
over the network's head, fixes the cases it was made for and makes others; the counts are too small to tell one form
from another with any confidence. `--avoid` stays off.
