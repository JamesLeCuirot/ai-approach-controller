# The thirteen recorded live hours flown again (5 and 6 December 2026)

Each recorded shadow-mode hour flown again offline by the network kept, trying before it speaks, from the arrivals it
handed over (`python -m approach.live.shadow refly`), each aircraft appearing when it was handed over live. Nine of the
hours kept no file of the arrivals as they were judged at handover; theirs are rebuilt from the session each flew.
`fly.sh` and `fly_safeguards.sh` are the commands; `python runs/shadow/flown_again/tally.py as_it_stands safeguards
three_options three_options_safeguards` sets them beside the real controllers.

- `<hour>_as_it_stands.json`: the network as it stands;
- `<hour>_safeguards.json`: with the safety check's margin and stack rules (`--level-margin 300`) and trying's
  catch-up (`--catch-up 300`);
- `<hour>_three_options.json`: with the look for a way straight in, the look for time and the look for a shorter final
  (`--way-in --quicker --shorter`);
- `<hour>_three_options_safeguards.json`: with both.

Minutes per arrival over the 210 aircraft the real controllers also landed (95 on 08R, 115 on 26L):

| | All | 08R | 26L | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- | --- | --- |
| The real controllers | 15.48 | 15.41 | 15.53 | | | | |
| As it stands | 16.48 | 16.86 | 16.16 | 212 of 213 | 0 | 2 | 0 |
| The safeguards | 16.45 | 16.94 | 16.05 | 213 | 0 | 0 | 0 |
| The three options | 15.97 | 16.13 | 15.84 | 213 | 1 | 0 | 0 |
| The three options and the safeguards | 16.02 | 16.18 | 15.89 | 213 | 0 | 0 | 0 |

The three options with the safeguards are quicker than the network as it stands in twelve hours and slower in one (by
0.31 minutes per arrival). `before_the_level_change/` holds the hours flown with the options and the safeguards before
trying could give a level to an aircraft told none: the same in every hour.
