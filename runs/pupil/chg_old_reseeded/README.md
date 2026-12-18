# The 32 change hours with the old standard flown again, trying reseeded (18 December 2026)

The 32 change hours (seeds 9505 and 9705) flown with the old standard (fa4ec00, before the level margin and the
departure band) and trying's draws of crews for its copies taken from another seed (`APPROACH_TRY_RESEED=1`), and
nothing else changed. `fly.sh` is the script as run; a restart stopped it with one hour left, which was flown again.

| 32 change hours | Losses of separation | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- |
| Old standard, as first flown | 3 | 12 | 4 | 19.26 |
| Old standard, trying reseeded | 7 | 3 | 6 | 19.09 |
| New standard (level margin and departure band) | 8 | 9 | 2 | 18.92 |
| New standard, margin paused around the change (`../chg_margin_paused`) | 6 | 10 | 4 | 19.13 |
| New standard with `--stack-seen` (`../chg_stack_seen`) | 6 | 10 | 3 | 19.15 |

The old standard went from 3 losses to 7 on the same hours with only trying's draws changed. Its 3 was luck, and
the change hours' gap between the old standard and the new (8 against 3) was mostly chance: flown again, the old
standard is within the new standard's range. What the change hours do show is how many losses they have whichever
way they are flown, about one in every four or five hours, against about one in fifty in ordinary busy hours. That,
not the margin, is the thing to work on.
