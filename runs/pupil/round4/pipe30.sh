#!/bin/bash
# The code with the new standard, from the frozen copy aac-nofore-fly: the check flights (all rules off; yesterday's standard; the new standard), judging hours 13 and 16 and the closed runway 305 as flown before
# (must equal guide_levels and sur_prop), and the live hour of 6 December 11:55 flown again by shadow mode with its traffic.
SC=/tmp/claude-0/s/673045013810/scratchpad; cd $SC/r3; PY=/home/user/aac-order/.venv/bin/python; NET=/home/user/aac-order/runs/pupil/pupil_64_trial.pt; export PYTHONWARNINGS=ignore
( bash $SC/nofore_checks.sh > $SC/noforechk/out.txt 2>&1; echo "check flights on the new standard's code flown" >> pipe.log ) &
( export OMP_NUM_THREADS=1 J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1 J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1" ROOT=/home/user/aac-nofore-fly
  for h in 13 16; do $PY gate.py nofore_same $NET $h $((h + 1)) plain --traffic-margin > logs/gate_nofore_same_$h.log 2>&1; done; $PY gate.py nofore_same $NET 305 306 plain --closures 1 --traffic-margin > logs/gate_nofore_same_305.log 2>&1; echo "three hours flown again on the new code" >> pipe.log ) &
( cd /home/user/aac-nofore-fly; h=2026-12-06T1155; o=$SC/noforechk/live_$h; .venv/bin/python -m approach.live.shadow refly --out $SC/shadow_hours/$h --feed data/raw/live/egkk/$h.jsonl --seed 1 --save $o.session.json > $o.log 2>&1; tail -1 $o.log | grep '^{' > $o.json; echo "live hour flown again: $(python3 -c "
import json; r=json.load(open('$o.json')); print({k: r.get(k) for k in ('handed_over','landed','separation_losses','losses_with_departures','losses_with_others','go_arounds','gaps_inside_minimum','minutes_per_arrival')})" 2>&1 | tail -1)" >> $SC/r3/pipe.log ) &
wait; echo "all checks of the new standard done" >> pipe.log
