# Round 7: how close the AI passes to departures and other traffic

Round 6 left eleven losses of separation with departures and other traffic over 90 hours, too few to try cures on. Close calls with that traffic are
counted now (`close_traffic`: within 3.3 NM and less than 900 ft; wider bands at 3.6, 4 and 4.5 NM).

## The gap to the real controllers

On the same 35 hours, which share no traffic with any flown before (`newhours.py`), 624 arrivals each (`paired_real.py`):

| | Our AI (the standard) | Real controllers | t |
| --- | --- | --- | --- |
| Losses with departures / other traffic | 0 / 7 | 3 / 0 | |
| Within 3.3 NM | 9 | 6 | 0.6 |
| Within 3.6 NM | 34 | 9 | 3.0 |
| Within 4 NM | 55 | 17 | 3.3 |
| Within 4.5 NM | 97 | 31 | 4.5 |

Most of the real controllers' are low over the airport, a landing and a take-off (`near_real.py`, `nearmap.py`). With the arrival at 4,000 ft or more, on 48
hours, the network flying alone came within 4.5 NM 122 times and the real controllers 9 times. The guide asks for 3.3 NM and no more, so the network goes by as
close as that allows.

Real tracks are looked at every four or eight seconds and ours every step, which misses a little of the real closeness and cannot explain a gap this size.

## The network alone shows the same, in minutes

On 37 of the new hours the network alone, with the guide, had 13, 34, 69 and 120 passes within the four bands, and with the look-ahead 9, 36, 61 and 106. It flies an
hour in about 25 seconds, against ten minutes or more, so a cure can be tried on it first (`where6.py`, `quick.py`; every version's scores in `quick.json`).

## Arrivals kept as high as real ones: no

Six of the standard's first 15 losses with traffic had the arrival under the lowest height real arrivals fly there in the minutes before (`below2.py`).

* **Every floor of 6,500 ft or more** (`APPROACH_REAL_FLOORS=6500`, `pipe80.sh`). With the look-ahead over 19 hours: 1 loss with traffic against 4, 1 pass within 3.3 NM against 6
  (t -2.0), 18.20 minutes an arrival against 17.76. All the time went in one hour, 24.0 minutes against 18.4: the floor round WILLO is 7,000 ft, so arrivals that
  the standard takes past the stack at 6,000 ft were kept at its lowest level, held there and sent the long way round (`why440.py`, `path440.py`).
* **Floors of 9,000 ft or more** (`pipe81.sh`), where all six were. That hour came back to 18.4. Over 16 hours it had not been made from: 2 losses against 3, 21 passes within 4 NM
  against 23, 18.24 minutes against 17.76, and another hour jammed. Alone on 48 quick hours it had 2 losses with traffic against 6; with more room it had 5 there, and 7 against
  5 on 80 other hours with 20 aircraft not landed. The 2 was luck.

## More room from traffic: yes, on quick hours

`APPROACH_GUIDE_ROOM_NM`: the guide keeps that much more from departures and other traffic a minute ahead and further. The arrival at 3,000 ft or more:

| Network alone | 48 hours: standard | 1 NM | 2 NM | 80 other hours: standard | 1 NM |
| --- | --- | --- | --- | --- | --- |
| Within 3.3 NM of traffic | 16 | 11 | 8 | 19 | 10 |
| Within 4 NM | 78 | 31 (t -4.1) | 17 (t -5.1) | 103 | 39 (t -5.2) |
| Within 4.5 NM | 126 | 93 | 41 | 169 | 103 |
| Losses with traffic | 6 | 6 | 5 | 5 | 3 |
| Losses between arrivals | 39 | 28 | 35 | 71 | 71 |
| Close calls between arrivals | 43 | 45 | 60 (t 2.0) | 118 | 120 |
| Go-arounds | 26 | 24 | 30 | 48 | 47 |
| Minutes per arrival | 17.89 | 17.64 | 17.80 | 17.96 | 17.76 |

The 80 hours were not used to choose it. Two miles brings arrivals closer to one another, so one mile is the one to fly.

It leaves the losses. Before the standard's 18 so far, the guess of where the other aircraft would be fell roughly three ways: a pass only just clear, which more
room should catch; a height 800 ft or more out; and a loss foreseen while an answer of the look-ahead's stood, which the guide leaves alone unless it may step in.

**With the look-ahead**, on the 48 new hours: more room alone, and with the guide stepping in, beside the standard (`pipe94.sh`). Being flown.

The scripts are kept as they were run, with the paths of the machine they ran on.
