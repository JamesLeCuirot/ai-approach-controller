# The stall guard (9 and 10 December 2026; the user's decision to build it, off until the user decides)

`fly --stall-guard MIN` (`Flight.stall_s`): an aircraft of the network's that has held for MIN minutes, the lowest
holding, with the runway open and no aircraft that is not holding nearer the runway than it, is handed to the
teacher, who brings it in.

Why: on the 120 test hours the trial-world network left the last aircraft of a quiet hour (session 41, five
arrivals) holding at TIMBA, brought down to 3,000 ft in the hold and never turned in, for 25 minutes until the hour
ran out; the network kept landed it in 14 minutes.

- Test session 41 with the guard at 5 minutes (`test_session_41_with_guard.csv`): all five landed, 15.4 minutes an
  arrival, one aircraft taken in.
- The 48 practice hours in the decided setup with the guard at 5 minutes (`practice48/`, `fly48.sh`, 6613cff): the
  guard never acted, and every session came out as the trial-world network's record without it
  (`../trial_lesson/practice48`), to the figure: 753 landed, no loss of separation of any kind, 1 go-around, 1 pair
  inside the spacing, 17.08 minutes an arrival.

It costs nothing where nothing stalls, and it ends the one stall seen. Whether it becomes part of the standard is the
user's to decide.
