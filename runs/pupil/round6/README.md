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

