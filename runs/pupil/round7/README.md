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

## With the look-ahead: it holds up

The 48 new hours, 878 arrivals, all landed in every version (`pipe94.sh`, `high.py`; every hour's scores in `hours.json`):

| | Standard | 1 NM more room | The same, the guide stepping in | Real controllers |
| --- | --- | --- | --- | --- |
| Within 3.3 NM of traffic | 15 | 5 | 7 | 13 |
| Within 4 NM | 74 | 30 (t -5.1) | 30 (t -5.1) | 31 |
| Within 4.5 NM | 136 | 117 | 115 | 56 |
| Losses with traffic | 7 | 4 | 5 | 6 |
| Losses between arrivals | 1 | 1 | 1 | |
| Close calls between arrivals | 5 | 4 | 2 | |
| Go-arounds | 2 | 7 (t 1.7) | 3 | |
| Pairs landing too close | 3 | 2 | 2 | |
| Minutes per arrival | 17.70 | 17.71 | 17.60 | |

"Stepping in" is `APPROACH_GUIDE_STEPS_IN_S=120`: the guide overrides the look-ahead's answer where a loss with traffic is foreseen within two minutes. It has the same
gain with fewer go-arounds than more room alone (t -2.1). It is the version flown on 54 hours in round 6, before these close calls were counted. Over the 102 hours, 1,912
arrivals, against the standard: losses with traffic 6 and 11, between arrivals 3 and 1, close calls between arrivals 10 and 8, go-arounds 16 and 13, pairs too close 10 and 7,
18.27 and 18.31 minutes. Only the close calls with traffic are beyond chance.

What it does not do is move ours to where the real controllers' are. Theirs are mostly a landing and a take-off low over the airport.

## Why there were seven go-arounds

Six of the hours were flown again with everything kept (`pipe95.sh`, `goaround.py`, `broken.py`), and seven approaches that failed traced:

* two were the guide's: an arrival held at 7,000 and then 8,000 ft just before its turn onto the final, and one turned 15 degrees late;
* two were the look-ahead's: it held a heading for a minute, and the arrival, cleared for the approach meanwhile, flew straight across the final;
* one was turned the wrong way by the network as it was cleared, and flew away from the final for five minutes;
* one turned on 2,600 ft too high with nobody having changed anything, and one was an ordinary go-around behind another.

The second kind has nothing to do with the room, and the standard has it too. `APPROACH_HELD_LAPSES` (off) drops the held heading once the approach is cleared. Flown on the same 48 hours
beside the version recommended (`pipe96.sh`), it changed 16 of them and helped none of the counts: go-arounds 4 and 3, losses with traffic 3 and 5, passes within 4 NM 32 and 30, 17.63 and
17.60 minutes, all within chance. The fault is real and too rare to matter here. It stays off.

## Three more tries at the losses left, on quick hours (`pipe97.sh`)

All on top of 1 NM more room, over the 48 and the 80 hours together (the standard first; the arrival at 3,000 ft or more):

| Network alone, 128 hours | Standard | 1 NM | 1 NM, heights allowed for over 120 s | over 210 s | 1.5 NM |
| --- | --- | --- | --- | --- | --- |
| Within 3.3 NM of traffic | 35 | 21 | 13 | 23 | 22 |
| Within 4 NM | 181 | 70 | 68 | 87 | 61 |
| Within 4.5 NM | 295 | 196 | 189 | 204 | 148 |
| Losses with traffic | 11 | 9 | 10 | 12 | 7 |
| Losses between arrivals | 110 | 99 | 89 | 94 | 83 |
| Close calls between arrivals | 161 | 165 | 164 | 156 | 155 |

None is clearly better than 1 NM. Allowing for the traffic's spread of heights further ahead does not reach the losses where its height was guessed wrong.

## The surprises, in the wider world

30 hours with the look-ahead, six each with a closed runway, a landing rate, an emergency, storms and a runway change, 559 arrivals, all landed (`pipe98.sh`, `sur98.py`). The standard, then 1 NM
more room with the guide stepping in:

| | Losses: arrivals / departures / other | Within 4 NM of traffic | Close calls between arrivals | Go-arounds | Pairs too close | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| Closed runway | 0/0/0, 0/0/0 | 7, 4 | 0, 2 | 1, 4 | 0, 2 | 19.21, 19.98 |
| Landing rate | 0/0/0, 0/0/0 | 9, 2 | 2, 2 | 1, 0 | 0, 2 | 19.16, 18.21 |
| Emergency | 0/0/0, 0/0/1 | 11, 5 | 1, 1 | 1, 0 | 1, 1 | 17.36, 16.87 |
| Storms | 0/1/0, 0/0/0 | 11, 4 | 3, 1 | 0, 1 | 0, 2 | 19.03, 18.62 |
| Runway change | 0/0/0, 0/0/0 | 14, 10 | 3, 0 | 0, 1 | 0, 0 | 19.40, 19.79 |
| **All** | 0/1/0, 0/0/1 | 52, 25 (t -4.4) | 9, 6 | 3, 6 | 1, 7 (t 2.3) | 18.80, 18.65 |

One loss in 30 hours either way, no loss between arrivals, and no aircraft into a storm cell.

**Pairs landing too close** go the wrong way. Over all 132 hours this version has flown beside the standard (`total.py`, 2,471 arrivals): pairs 17 against 8 (t 1.9), go-arounds 22 against 16 (1.1), losses
with traffic 7 against 12 (-1.4), losses between arrivals 3 against 1 (1.4), close calls between arrivals 16 against 17, 18.35 minutes against 18.42. The six surprise hours with such a pair
were flown again with everything kept (`pipe99.sh`, `toolate.py`):

| Hour | Pair | Joined the final | Landed | Needs | Had the guide a hand in it? |
| --- | --- | --- | --- | --- | --- |
| 568, wider spacing asked for | VLG7SR behind an A321 | 4.2 NM | 3.33 | about 4 | No |
| 430 | EZY62BK behind an A320 | 3.8 | 2.97 | 3 | Yes, both turned 15 to 30 degrees at the turn on |
| 440 | EFW61U, an A321, behind an A380 | 4.6 | **4.01** | **7** | No |
| 583 | EZY982X behind an A321 | 3.3 | 2.89 | 3 | Yes |
| 447 | VLG6305 behind an ATR 72 | 4.0 | 2.47 | 3 | No |
| 447 | EZY14AV behind an A321neo | 4.1 | 2.92 | 3 | No |
| 570, as with the standard | TOM90E behind a 787 | 5.6 | 4.99 | 5 | Some way back |

Where the guide had a hand in it the pair was a tenth of a mile short or less. The common cause is the one ahead slowing to its approach speed first. The rise is mostly chance, with perhaps a small part the guide's.

The third is another matter. The aircraft were turned on 4.6 NM apart where 7 is needed behind an A380, and nothing the look-ahead tried mended it. Of 38 pairs with a heavier aircraft ahead in the hours kept
(`wakes.py`, without two that had gone around), it is the only one badly short. Flights now record how far inside its spacing the worst pair was (`worst_gap_short_nm`, `gaps_short_by_1nm`), and
`APPROACH_GAP_COST` (off) makes the look-ahead count a pair for more the further inside it is: until now a pair a hundredth of a mile short cost as much as this one.

## The version proposed

Standard from 27 December 2026 (the user's decision), in `fly` and in shadow mode.

`APPROACH_GUIDE_ROOM_NM=1`, `APPROACH_GUIDE_STEPS_IN_S=120` and `APPROACH_GAP_COST=3`, on the 48 new hours and the 30 surprise ones, 1,437 arrivals, all landed (`pipe100.sh`, `cost.py`):

| 78 hours | Standard | More room, stepping in | The same, the shortfall counted | t, last against the standard |
| --- | --- | --- | --- | --- |
| Within 3.3 NM of traffic | 20 | 11 | 9 | -2.3 |
| Within 4 NM | 126 | 55 | 52 | -7.0 |
| Within 4.5 NM | 225 | 198 | 190 | -2.4 |
| Losses with traffic | 8 | 6 | 6 | -0.6 |
| Losses between arrivals | 1 | 1 | 1 | 0 |
| Close calls between arrivals | 14 | 8 | 6 | -2.0 |
| Pairs landing too close | 4 | 9 | 5 | 0.4 |
| Go-arounds | 5 | 9 | 7 | 0.6 |
| Minutes per arrival | 18.13 | 18.01 | 18.06 | |

With the shortfall counted no pair was more than 0.16 NM short. The hour with the A380 has none. The gain is all on the surprise hours (pairs 7 to 3); on the ordinary ones nothing changes.

The scripts are kept as they were run, with the paths of the machine they ran on.

## The recorded live hours

The two live hours of 6 December 2026 in shadow mode, with their departures and other traffic, each flown with four sets of crews by the standard of 25 December and by the new one of 27 December (`pipe102.sh`,
`live_new.py`, figures in `live.json`). Every arrival landed.

| | First hour, 60 arrivals | Second hour, 88 arrivals | Both |
| --- | --- | --- | --- |
| Losses of separation | 0, then 1 | 0, then 1 | 0, then 2 |
| Within 4 NM of other traffic | 8, then 4 | 10, then 5 | 18, then 9 |
| Go-arounds | 0, then 3 | 2, then 5 | 2, then 8 |
| Minutes per arrival | 18.35, then 18.38 | 18.85, then 20.41 | 18.64, then 19.58 |

Close passes are halved, as on the 78 hours. Go-arounds and time are worse, which the 78 hours did not show. It is two hours of traffic flown four times over, so the eight flights are not eight separate pieces of evidence:
the three go-arounds of the first hour are one aircraft (RYR81UL) with three sets of crews, turned straight in from 7,000 ft at 15 NM and too high at 1,000 ft.

The two losses: an arrival and a departure that climbed 4,000 ft a minute after being level (guessed 1,150 ft too low a minute ahead), and two arrivals at the WILLO stack, one sent down into the hold as the other
left it.

Which part costs the time (`pipe104.sh`, `parts.py`), over both hours:

| 148 arrivals each | Standard of 25 December | The extra room and stepping in | The same, the shortfall counted up to a limit | Counted without one (27 December) |
| --- | --- | --- | --- | --- |
| Within 4 NM of other traffic | 18 | 10 | 10 | 9 |
| Losses of separation | 0 | 1 | 1 | 2 |
| Go-arounds | 2 | 4 | 3 | 8 |
| Minutes per arrival | 18.64 | 18.55 | 18.77 | 19.58 |

The first hour is the same with and without the shortfall counted, go-arounds and loss included. The second is not: 18.67 minutes without, 20.41 with, and slower with every set of crews. Without a limit, a pair foreseen
four miles short costs 15 in the look-ahead's score where a loss of separation costs 5. `APPROACH_GAP_COST_MAX=2` (off) limits a pair to what a loss costs. With it the second hour takes
19.03 minutes. The storm hour with the A380 has no pair too close (one, 3 NM short, without the count), with a go-around and 20.3 minutes against 18.9 without the count and 18.7 without the limit. Being flown on the 78
hours (`pipe105.sh`).

## The wake spacing was wrong on RECAT-EU days

Gatwick has used RECAT-EU since 26 March 2025: 62 of the 106 recorded days, 88 of the 120 test hours and every live hour. Two faults, found on 27 December from the live hours:

- The list of types was provisional, and a type not on it counted as an A320: 334 of 21,646 arrivals on those days, 54 of them wide-bodies (A330neo, 777-200LR), and every light jet. The 757 was in the wrong category too.
- The look-ahead's copies judged the spacing on the final by the UK minima whatever the day.

So the pairs too close on those days were undercounted, for our AI, for other entrants and for the real controllers. In the second live hour a PC-24 landed 3.2 to 5.0 NM behind an A330-800, where it needs 7, in 3 of 4 flights
with the old standard and 4 of 4 with the extra room, and none was counted (`live_gaps.py`). Standard from 29 December (the user's decision): EASA's list (Datasheet TE.GEN.00400-006, issue 2021-12) and
the scheme of the day in the copies. `APPROACH_WAKE_OFFICIAL=0` is as before. The second live hour with it (`pipe108.sh`), 88 arrivals each, all landed:

| With the spacing put right | Standard of 25 December | The extra room and stepping in | The same, the shortfall counted (27 December) |
| --- | --- | --- | --- |
| Within 4 NM of other traffic | 7 | 3 | 2 |
| Losses of separation | 0 | 1 | 0 |
| Pairs landing too close (the worst, short by) | 2 (1.9 NM) | 1 (0.9 NM) | 0 |
| Go-arounds | 0 | 0 | 1 |
| Minutes per arrival | 18.70 | 18.80 | 19.25 |

On the UK days the two bad misses were both behind an A380 (hours 440 and 596). The shortfall counted with a limit let the second through (`pipe105.sh`, stopped at 27 hours). 

The 78 hours again with it put right, 1,437 arrivals each, all landed: the 40 on RECAT-EU days flown anew (`pipe109.sh`, `wake40.py`, `wake40.json`), the 38 on UK days as they were, which it cannot change (`full78.py`):

| 78 hours | Standard of 25 December | The extra room and stepping in | The same, the shortfall counted (27 December) | t, last against first |
| --- | --- | --- | --- | --- |
| Within 3.3 NM of traffic | 21 | 10 | 9 | -2.5 |
| Within 4 NM | 126 | 55 | 55 | -6.6 |
| Losses of separation | 10 | 6 | 6 | -1.3 |
| Close calls between arrivals | 14 | 10 | 9 | -1.2 |
| Pairs landing too close | 5 | 9 | 5 | 0.0 |
| Go-arounds | 5 | 10 | 9 | 1.1 |
| Minutes per arrival | 18.12 | 17.99 | 18.06 | -0.4 |

Without the shortfall counted two pairs landed more than a mile inside their spacing (3 NM behind an A380, and 1.15 in a landing-rate hour); with it none was more than 0.2 inside. It costs 0.07 minutes an arrival here and 0.45
in the second live hour. The advice of 27 December to leave it out rested on flights with the spacing wrong and is withdrawn.
