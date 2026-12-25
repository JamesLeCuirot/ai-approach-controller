# Round 4: the network could not see the aircraft it does not control

**Read with this in mind (found on 25 December, `../round6`):** every figure here without foresight still had some of it. Other traffic was
saved only within 10 NM of the RMAs and taken to be seen 120 s before its saved track begins (`APPROACH_SEEN_S`), on a line back from its
true place of entry. All the versions compared had it alike.

**Standard from 23 December 2026 (the user's decision):** no foresight, the guide with pairs of arrivals, the look-ahead's answers left alone,
the margin with traffic and the departure rule.

Until 22 December 2026 the network's picture had a row for each arrival and, of the departures, only how many were
waiting to go. A departure in the air, or a Heathrow flight crossing overhead, was invisible to it. Whatever kept its
arrivals clear of them came from outside it: the safety check, which refuses an instruction, and the look-ahead, which
looks at a few changes every half minute. No lesson so far could have taught it to avoid them.

## The guide

`approach/ai/traffic.py`, `APPROACH_TRAFFIC_GUIDE=known` (off). For each arrival, every ten seconds, it works out whether what
the network wants would lose separation with a departure or other traffic in the next three and a half minutes, going by
where they are likely to go (no foresight). If so it makes the smallest change of level or heading that stays clear.
`APPROACH_GUIDE_PAIRS_S=120` does the same for two arrivals up to two minutes ahead.

80 ordinary judging hours, 1,540 arrivals, the network alone (no look-ahead), without foresight (`hours.json`):

| | Today's network | With the guide, pairs of arrivals 120 s ahead |
| --- | --- | --- |
| Losses between arrivals | 110 | 56 |
| Losses with departures | 45 | 6 |
| Losses with other traffic | 25 | 2 |
| Every loss | 180 | 64 (t -7.4) |
| Close calls | 136 | 103 |
| Go-arounds | 39 | 38 |
| Pairs inside the spacing | 114 | 109 |
| Not landed | 6 | 7 |
| Minutes per arrival | 17.99 | 17.87 |

Without the pairs (`guide2`, 29 hours) the losses with traffic went but those between arrivals rose (30 to 42). Pairs 60 s
ahead: 21. Knowing where the traffic really went (`guide_real`) was no better than guessing: 4 losses with traffic over 51
hours, against 7 over 46.

Of the losses between arrivals that are left, four in five are between two aircraft established on the final approach:
spacing, which the guide does not look at. Between two aircraft being vectored there are next to none.

## With the look-ahead

The guide (pairs of arrivals 120 s ahead) with the look-ahead, without foresight, on the 36 judging hours, 762 arrivals
(`with_the_look_ahead.json`; the others in `../round3/thirty_six_hours.json`):

| | With foresight | Without, no guide (`seen_ahead`) | With the margin | With the margin and the guide |
| --- | --- | --- | --- | --- |
| Losses between arrivals | 1 | 1 | 3 | 0 |
| Losses with departures | 0 | 2 | 1 | 2 |
| Losses with other traffic | 1 | 4 | 2 | 1 |
| Every loss | 2 | 7 | 6 | 3 |
| Close calls | 3 | 8 | 8 | 8 |
| Go-arounds | 3 | 8 | 6 | 1 |
| Pairs inside the spacing | 2 | 0 | 2 | 8 |
| Not landed | 6 | 6 | 6 | 0 |
| Minutes per arrival | 18.83 | 19.06 | 19.25 | 18.49 |

Losses 7 to 3 is not beyond chance (t -1.1); go-arounds 8 to 1 are (t -2.2), and so, the wrong way, are the pairs inside their spacing,
0 to 8 (t +3.2), one in each of eight hours. The time is hour 67, which jammed in every other version (32 minutes an arrival, 18 with
the guide); without it the guide is 0.2 minutes quicker than no guide and level with foresight. Two of the three losses came
60 and 70 s after the arrival was handed over.

The likely cause of the pairs: the look-ahead chooses a heading or a level in copies, with the gaps on the final among what it
looks at, and the guide, which does not look at them, then changed it. `APPROACH_GUIDE_YIELDS=1` leaves alone an aircraft the
look-ahead has just told something of its own (`pipe20.sh`).

So flown (`with_the_look_ahead_yielding.json`), the same 36 hours:

| | With foresight | Without, no guide | Guide | Guide, the look-ahead's answers left alone |
| --- | --- | --- | --- | --- |
| Losses between arrivals | 1 | 1 | 0 | 0 |
| Losses with departures | 0 | 2 | 2 | 2 |
| Losses with other traffic | 1 | 4 | 1 | 0 |
| Every loss | 2 | 7 | 3 | 2 |
| Close calls | 3 | 8 | 8 | 9 |
| Go-arounds | 3 | 8 | 1 | 3 |
| Pairs inside the spacing | 2 | 0 | 8 | 5 |
| Not landed | 6 | 6 | 0 | 0 |
| Minutes per arrival | 18.83 | 19.06 | 18.49 | 18.51 |

As many losses and go-arounds as with foresight. The pairs inside their spacing are fewer (5) but not gone: against no guide still beyond
chance (t +2.4), against foresight not (t +1.1). Hour 67 cleared again. Both losses are with departures the simulated
departure controller had stopped, whose climb had been guessed 2,000 ft or more too high two minutes before.

With the departure rule on top (`APPROACH_DEP_LEVELS=1`: the simulated departure controller stops a departure 1,000 ft clear of an
arrival, where it used to stop it wherever it was; `pipe21.sh`, `with_the_look_ahead_and_the_departure_rule.json`), the same 36
hours beside the last column above: 1 loss against 2, 5 close calls against 9, 2 go-arounds against 3, 5 pairs inside their spacing
either way, 18.56 minutes against 18.51: level or better, within chance. What is beyond it is the departures: 6 held on their
climb for 13 minutes in all, against 30 for 72 (t -4.1). Under the real arrivals the old rule stops 3 of 162 real departures,
this one none. The loss left came 60 s after the arrival was handed over.

### The pairs that land too close

The five left with the guide and the departure rule were flown again with everything kept (`keeping.py`, `kept_gaps.py`): 2.79,
2.81, 2.94, 2.95 and 2.95 NM at landing. They had joined the final properly spaced, and closed up because the one ahead slowed
to its approach speed first. Two answers were tried:

* `APPROACH_GAP_MARGIN_NM=0.3`: the look-ahead counts a pair as too close with up to 0.3 NM more than the minimum between them. Over four
  hours the pairs went from 3 to 1, but the look-ahead made nearly twice the changes, every hour was slower (19.4 minutes against 18.4) and
  there was a loss of separation and a go-around. Stopped.
* `APPROACH_FINAL_ROOM_NM` (`approach.ai.traffic.final_speed`): how far apart the two will be as the first one lands is reckoned from their
  speeds, and the second one is slowed early, never below 160 kt, where that is less than the minimum and this much room. The network
  alone with the guide, 80 hours: pairs inside their spacing 109 to 64 with no room to spare (t -4.0) and 77 with 0.2 NM (t -3.1); every
  loss 64 to 55 and 45; not landed 7 to 0; 17.87 minutes an arrival to 17.64 and 17.71.
  With the look-ahead, on 16 of the 36 hours beside the guide and the departure rule alone, it is no gain: 4 pairs against 5, 2 losses
  against 1, 6 close calls against 1, 18.41 minutes against 18.31. The look-ahead manages the speeds on the final already. Stopped there
  (`with_the_look_ahead_slowed_early_on_the_final.json`); it stays off, and is of use only to the network flying alone.

### On the five surprises

What is proposed as the standard (no foresight, the margin, the guide leaving the look-ahead's answers alone, the departure rule) beside the
standard of 21 December, which has foresight, on six judging-day hours of each surprise that had never been flown (`pipe26.sh`,
`sur_score.py`, `surprises.json`), 30 hours, 565 arrivals, all landed:

| | Standard of 21 December, with foresight | Proposed, without |
| --- | --- | --- |
| Losses of separation | 1 | 2 |
| Close calls | 3 | 6 |
| Go-arounds | 5 | 9 |
| Pairs inside the spacing | 7 | 4 |
| Departures held on their climb | 25 | 9 |
| Minutes per arrival | 18.78 | 19.21 (t +2.3) |

Minutes by surprise: closed runway 20.75 / 21.55, landing rate 18.77 / 19.53, emergency 17.77 / 18.38, storms 17.17 / 16.98, change of runway
19.47 / 19.58. Safety is level as far as 30 hours can tell; the time is not. No aircraft went into a storm cell. The first start of these flights had left
the closures, rates and emergencies out (`gate.py` flies its own sessions, and they are drawn into the command line's): stopped
within minutes and none of it kept. 
The same 30 hours without foresight and without the guide, the margin or the departure rule (`pipe27.sh`, `sur3_score.py`), and all 66 hours together (these
and the 36 above, 1,327 arrivals):

| | Surprises: foresight / no guide / proposed | All 66 hours: foresight / no guide / proposed |
| --- | --- | --- |
| Losses of separation | 1 / 6 / 2 | 3 / 13 / 3 (proposed less no guide t -2.3) |
| of them with departures or other traffic | 0 / 5 / 1 | 1 / 11 / 2 (t -2.4) |
| Close calls | 3 / 2 / 6 | 6 / 10 / 11 |
| Go-arounds | 5 / 3 / 9 (t +2.0) | 8 / 11 / 11 |
| Pairs inside the spacing | 7 / 6 / 4 | 9 / 6 / 9 |
| Departures held on their climb | 25 / 25 / 9 | 64 / 64 / 15 (t -4.7) |
| Not landed | 0 / 0 / 0 | 6 / 6 / 0 |
| Minutes per arrival | 18.78 / 18.90 / 19.21 | 18.81 / 18.99 / 18.85 |

Losing foresight costs ten losses of separation over the 66 hours, and what is proposed wins them all back in the same time per arrival. (The guide and
the departure rule were settled on the 36, which so flatter them; the 30 were fresh.) What it costs is in the surprises: 0.3 minutes an arrival against no
guide (t +1.6), most of it in emergencies (17.50 to 18.38), and go-arounds in closures.

Two of these hours were flown again with everything kept, with and without the guide (`pipe28.sh`, `kept_two.py`). The closed runway (301, 27.3 minutes
an arrival against 24.7): two aircraft taken the long way round by what the network and the look-ahead chose later, and the queue behind them. The emergency
(312, 21.3 against 18.4): one arrival the guide held off its base leg for 90 s, one the look-ahead kept high, both before the emergency was declared, and nine
behind them three minutes late or more.

So the guide was made to count the miles a turn adds (`APPROACH_GUIDE_MILES`, `pipe29.sh`). The network alone, 80 hours, counted once and twice: every loss 64
to 74 and 96 (t +2.5), go-arounds 38 to 55 (t +2.4) and 64 (t +2.9), 17.87 minutes an arrival to 17.93 and 17.90. Worse, and no quicker: the turn that
adds no miles is the turn towards the others on their way in. It stays off.

## Eyes, and lessons

`collect.py` flies the network alone with the guide on training hours and keeps every step; `learn4.py` teaches it the
answers the guide changed and holds every other answer to its own odds. Three networks so far:

* **n1** (212 hours). Shown the traffic, 25 more columns for each arrival (how soon it would lose separation as it has been
  told, at each level from 3,000 to 14,000 ft, on each twelfth of the compass), and taught all through. On hours kept out it
  gave the guide's answer half the time (5% before), but its ordinary flying went: over ten hours alone 17 go-arounds
  against 3, 23 losses between arrivals against 9, 21.9 minutes an arrival against 18.3 (`n1_alone.txt`).
* **n2** (250 hours). The eyes are a part of their own (`Pupil.eyes`) that adds nothing for an aircraft they show nothing
  for, only that part is taught, and they see pairs of arrivals too. Losses with traffic over eight hours alone 13 to 4, but
  14 go-arounds against 2 and 18 losses between arrivals against 7 (`n2_alone.txt`). The eyes show something for three aircraft in ten,
  and the lesson had been weighted so that a guided answer counted some fourteen times one that was not: the network
  had learnt that the guide acts far more often than it does.
* **n3** (292 hours). As n2 with every answer counting the same (`--even`). The guide's answer 30% of the time on hours kept
  out, and another answer where the guide left it in 0.5% of cases. Over 18 hours alone its ordinary flying was as before (18
  losses between arrivals and 5 go-arounds either way) and its losses with traffic 14 against 21; the guide itself leaves 3
  (`n3_alone.txt`). With the guide, over 43 hours, level with today's network with the guide: 26 losses against 25
  (`n3_guided.txt`). Copying the guide adds nothing to using it; collecting stopped at 380 hours.

What is left for the network with the guide is spacing on the final. Of 87 losses there over the 80 hours (counted from places
kept every ten seconds), half began with the follower joining 3.2 to 3.5 NM behind: the one ahead slows to its approach speed first, and
the gap closes to under 3 NM about two minutes later. In the other half it joined closer than that.

Shown each gap 0.4 or 0.8 NM smaller than it is (fly's `--caution`; `caution.sh`), the network with the guide had 47 and 46 losses
between arrivals over the 80 hours against 56, 102 and 97 pairs inside the spacing against 109, and took 0.04 and 0.12 minutes more
an arrival: the right way, but small, and within chance.

The scripts are kept as they were run, with the paths of the machine they ran on.

## The new standard checked (23 December)

- **The code.** With the new rules off, both check flights equal their records, and with yesterday's standard they equal yesterday's
  check. Judging hours 13 and 16 and closed-runway hour 305 come out as measured before, on every figure. All 298 tests pass.
- **The two check hours with the new standard:** 15 of 15 at 15.3 minutes an arrival (15.4 before), and 23 of 23 with one
  go-around at 18.3 (none, 17.8). They have no departures or other traffic, so only the guide's other half, pairs of arrivals, acts.
- **The recorded live hours of 6 December in shadow mode,** each flown with two sets of crews, as on 21 December:

| Four flights, 74 arrivals | Landed | Losses: arrivals / departures / other traffic | Go-arounds | Minutes per arrival |
| --- | --- | --- | --- | --- |
| The standard of 21 December | 74 | 0 / 0 / 1 | 0 | 19.53 |
| The new standard | 74 | 0 / 1 / 1 | 0 | 19.05 |

- **The loss with a departure:** the arrival crossed 1,800 ft above it. It had been level at 5,300 ft and then climbed at up to
  3,900 ft a minute, faster than guessed, and they were 730 ft apart as they came 2.8 NM apart, moving away. Live, no
  departure controller holds a departure for our copy: the real one was kept clear of the real arrival.
- **The loss with other traffic** was a fault in shadow mode. The arrival had been handed over, went back over the region's
  ceiling, was judged again on the way down and taken for other traffic: the AI's copy of another arrival met the aircraft
  itself, which has a copy of its own. Three aircraft in the two hours were judged so. Fixed on 23 December (round 5).
- **A hole found on the way: traffic nobody is shown.** Other traffic is kept only within 10 NM of the RMAs
  (`NEAR_RMA_NM`), on the grounds that arrivals can't leave them. They are handed over at 40 NM, outside. In these hours
  they spent 5 to 14% of their time out there. In three of the eight flights (one with the old standard, two with the new) an
  arrival met BAW7TG, climbing out of Heathrow, 27 NM out (1.7 to 2.4 NM, less than 900 ft): the AI was never shown it and the score did not
  count it. The real controllers had none. The recorded hours are the same, for every entrant and for the real controllers' rows. (Put right on
  25 December: airliners are kept to 45 NM and 17,000 ft.)

