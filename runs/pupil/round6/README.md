# Round 6: the other traffic further out, and what the old world still gave away

On 25 December 2026 the user decided to add the traffic more than 10 NM outside the RMAs (`../round4`), where arrivals are handed
over and met aircraft nobody was shown. Airliners are kept to 45 NM and 17,000 ft now, in the 106 recorded days and in shadow mode.

**The data** (`rebuild.py`; all 106 days from adsb.lol again). 255,000 airliner tracks against 82,000. Gatwick's departures and private
aircraft are the same on every day. Put right on the way:

- an aircraft at the gate can still send its registration for a call sign: it goes by any airline's call sign it uses;
- the hours an airliner stands on the ground are left out but for 150 s either side of flying;
- about 1 track in 600 has positions that cannot be true (`jumps.py`), most of them 787s from far away, probably jammed or spoofed satellite navigation.
  One that landed at Heathrow said it was 13 NM from Gatwick, and gave the real controllers two losses of separation. A flight with three such
  jumps is left out.

The real controllers' losses on the 120 test hours come out the same (`recount.py`: 5 with departures, none with other traffic).

**The predictor** built again from the same 40 days (`pred.py`): on four days not in it, the median error of the other traffic is 0.6 NM two
minutes ahead against 1.5, and 1.9 after five against 9.2. Its sums are done for every aircraft at once now, three times quicker, with every
number the same (`same.py`).

**What the old world gave away.** "Without foresight" (23 December) other traffic was known as on radar, and radar sees further than the area that
was saved: an aircraft was taken to be known 120 s before its saved track begins, on a line back from there. But the track began where
it really came in, at its real height and climb. For up to two minutes the AI was told where a Heathrow departure would be when it
entered (`peek.py`). In the wider world a track begins at take-off or 45 NM out, and there is nothing to be told.

**The 36 judging hours, with the look-ahead** (762 arrivals, all landed; `pipe50.sh`, `pipe51.sh`; the same standard in both worlds):

| | Old world | Wider world |
| --- | --- | --- |
| Losses: arrivals / departures / other traffic | 0 / 1 / 0 | 0 / 2 / 5 |
| Close calls | 6 | 11 |
| Go-arounds | 3 | 6 |
| Pairs landing too close | 5 | 2 |
| Minutes per arrival | 18.76 | 18.88 |

The losses with other traffic are the change beyond chance (t 2.4). Four of the five are with Heathrow departures climbing out south-west, all
inside the area the old world had. The rebuilt predictor is better for that traffic everywhere (`climbers.py`).

**The four live flights** with shadow mode's wider area: 74 of 74 landed, no loss of any kind, one go-around, 18.54 minutes an arrival (18.72 before).
Counted against the raw recording, the flights before had three close passes further out that nobody was shown; these have none.

**Why the losses happen** (`yielding.py`, the hours replayed). The guide leaves an aircraft alone while an answer of the look-ahead's stands (up to five
minutes), and the look-ahead flew its copies with the likeliest guess of the traffic: in hour 6 it told an arrival to climb out of the way
of a departure that climbed faster, and the guide saw the loss 40 s ahead and could not say so. In hour 91 it was held off for the first half, then
chose another level every ten seconds. In hour 18 it was free, and trusted a guess of 3.3 NM that came out at 2.9. The network alone, with the guide
never held off, has 2 losses with other traffic in 80 hours; with the look-ahead there are 5 in 36.

**Looking further for the spread of heights does not help.** Network alone, 80 quick hours in the wider world (`pipe60.sh`): 76 losses of every kind at 60 s
(the standard), 81 at 120 s and 71 at 210 s, all within chance; with other traffic 2, 3 and 2.

**Three options for the guide, off:** `APPROACH_GUIDE_STEPS_IN_S` (it overrides the look-ahead where a loss with traffic is foreseen this soon),
`APPROACH_GUIDE_STICKS_S` (its answer stands so long, unless that leads into something) and `APPROACH_GUIDE_ROOM_NM` (more room from traffic a minute ahead
and further). Measured below. They stay off.

## The three options measured: they do not hold up

**On the 36 judging hours** (762 arrivals, all landed) all three together look perfect. The options were made from the losses of these very hours, so this
says little.

| 36 judging hours | Standard | All three (`pipe70.sh`) |
| --- | --- | --- |
| Losses: arrivals / departures / other traffic | 0 / 2 / 5 | 0 / 0 / 0 |
| Close calls | 11 | 3 |
| Go-arounds | 6 | 3 |
| Pairs landing too close | 2 | 2 |
| Minutes per arrival | 18.88 | 18.86 |

Stepping in alone was stopped after 18 of the 36 hours (`pipe71.sh`): 1 / 2 / 1 against the standard's 0 / 2 / 5 on the same hours, and 6 close calls against 4.

**On fresh hours, all three cost a minute.** Stopped after 15 hours, 293 arrivals (`pipe72.sh`): losses 1 / 0 / 2 against 0 / 1 / 1, and 0.97 minutes more an
arrival (t 3.7, slower in 12 of the 15). The likeliest cause is the sticking, because the time goes with it: the guide holds an arrival to a detour after
the traffic has passed.

**On fresh hours, two of them (steps in and room, without the sticking) are level** (`pipe73.sh`, `split.py`). 54 hours, 1,034 arrivals, all landed: 24 ordinary
and 6 each with a closed runway, a landing rate, an emergency, storms and a runway change.

| 54 fresh hours | Standard | Two of the options | t |
| --- | --- | --- | --- |
| Losses with departures and other traffic | 4 | 1 | -1.8 |
| Losses between arrivals | 0 | 2 | 1.4 |
| Losses of every kind | 4 | 3 | -0.4 |
| Close calls | 3 | 8 | 1.5 |
| Go-arounds | 11 | 13 | 0.4 |
| Pairs landing too close | 4 | 8 | 1.3 |
| Minutes per arrival | 18.83 | 18.83 | -0.3 |

Nothing here is beyond chance. If the first two rows are real, the options swap one kind of loss for the other. They stay off.

**The fresh hours were not all fresh** (`overlap.py`). The sessions differ in their start and their crews, but they are drawn from the same 229 recorded hours on 16
days, and 13 of the 54 share some of their real traffic with the judging hours (8 of them half an hour or more). One loss of the standard, SHT7N with
BAW7MY, is the same meeting in both sets. On the 41 hours that share nothing the picture is the same: 0 / 2 / 1 against 1 / 0 / 0, close calls 3 and 4, 18.78 and
18.69 minutes. New hours for judging have to be checked for this from now on.

**The standard over both sets**, 90 hours and 1,796 arrivals, all landed: no loss between arrivals, 4 with departures and 7 with other traffic, 14 close calls, 17
go-arounds, 6 pairs too close, 18.85 minutes an arrival. The losses left are with traffic the network cannot see.

`hours.json` has every hour's scores.

**Eleven losses are too few to work from**, so close calls with departures and other traffic are now counted too (`close_traffic` and its wider bands, the same
as between arrivals: within 3.3, 3.6, 4 and 4.5 NM at less than 900 ft; nothing about the flying changes). The real controllers on the 229 recorded hours, 4,529
arrivals (`real_close.py`): 15 losses with departures and 3 with other traffic, and 45, 78, 135 and 242 close calls. That is 4 losses in 1,000 arrivals, against
about 6 for the standard on its 90 hours, which chance could give. The standard's own close calls are not known yet: those hours were flown before the count.

**Where the eleven were** (`below.py`). None was below the lowest real arrivals fly at that place when it happened. Three (SHT7N, EZY92ZR and EZY97LY, all on
08R) had been 1,000 to 5,000 ft below it in the minutes before, under the Heathrow departures' climb.
