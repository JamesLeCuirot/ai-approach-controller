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
and further). All three together are flying the 36 hours (`pipe70.sh`).
