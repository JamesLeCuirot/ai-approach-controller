# Shadow-mode runs

Each folder is one shadow-mode run (`python -m approach.live.shadow`): the look-ahead controller flying the real Gatwick arrivals of that hour in the simulator, in real time, while the real controllers flew the real ones. It is named after the UTC time the run started.

The hours up to `2026-12-01T0628` were flown with the simulated crews of the old world (descent rates by height alone, a slowing rate drawn for each crew). From 1 December 2026 the hours are flown where they come down and slow down as real ones do, the standard from then on (`run.json` records it under `simulated_crews`; `--descents by_height --slowing drawn` flies an hour as the earlier ones were).

| File | What it holds |
| --- | --- |
| `run.json` | The run's settings, winds and scores, with the look-ahead's counts |
| `judged.json` | Every aircraft that entered the handover region (40 NM, 15,000 ft) while the run was handing over, and the spotter's chance that it was a Gatwick arrival |
| `shadow_session.json` | The AI's session: every aircraft every few seconds, and every instruction |
| `real_session.json` | The same arrivals as the real controllers flew them, scored with the same code |
| `compare.json` | Aircraft by aircraft: whether each was spotted and was really an arrival, and its minutes from handover to landing with the AI and in reality |
| `replay.html` | A radar replay of the AI's hour, with the real tracks in faint grey behind. Open it in a browser |

The recordings these were made from stay local (`data/raw/live/`, not committed).

A run whose `run.json` names a `trained_network` (from `2026-11-29T1602` on) was flown by a trained network giving every instruction itself, with no planner or look-ahead under it (`run --pupil`, [`approach/ai/pupil.py`](../../approach/ai/pupil.py)); its `run.json` has the network's count of instructions in place of the look-ahead's counts.

The aircraft positions come from [adsb.lol](https://www.adsb.lol)'s live feed, under the Open Database License (ODbL 1.0), so the files in these folders that are made from it are under the ODbL too.

`flown_again_2026-12-05.json` (5 December): the eleven hours flown again offline by the network kept from 4 December, trying before it speaks, from the arrivals each hour handed over live (`approach.live.shadow refly`, seed 1): as the network stands, and with both options as they are from 5 December (the look for a way straight in and the look for time, each made only where it comes right with extra sets of crews). All 179 arrivals landed both ways with no losses of separation, go-arounds or gaps inside the minimum. On the 178 aircraft the real controllers also landed in the hour: 16.32 minutes each as it stands and 15.87 with both options, against the real controllers' 15.30 (08R, 63 aircraft: 16.79, 16.10 and 14.88; 26L, 115 aircraft: 16.07, 15.74 and 15.53). Both options made every one of the eleven hours quicker. In the middle hour the network is 1.24 minutes per arrival slower than the real controllers as it stands and 0.78 with both options; it is quicker than them in 2 of the 11 hours either way.

`flown_again_2026-12-21.json` (21 December): shadow mode brought up to today's standard (`approach.live.shadow`'s
defaults from that day), and all fifteen recorded hours flown again offline with it from the arrivals each handed
over live (`flown_again/fly_2026-12-21.sh`, `flown_again/tally_2026-12-21.py`). Every one of the 250 arrivals
landed, with no loss of separation, no go-around, no landing pair inside the spacing and 2 close calls. The network of
5 December, flown again the same way on thirteen of the hours, had 2 go-arounds and one aircraft not landed, and was
0.35 minutes an arrival quicker (16.49 against 16.84). Against the real controllers, on the 222 aircraft both landed in
the thirteen hours with a comparison, our AI took 16.96 minutes from handover to landing and the real controllers
15.69; the real controllers had no loss of separation and no go-around on these hours either. These live hours are
quieter than the test hours, where our AI is the quicker. Live departures and the other traffic are not in these
flights yet.

