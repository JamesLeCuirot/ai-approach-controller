#!/bin/bash
# The live hours with the extra room and stepping in but no shortfall counted (APPROACH_GAP_COST=0), from aac-says-fly: which part of the new standard brings the look-ahead's late climbs. "room" beside std and prop.
# r6/live_new/room_*. Compare: python3 r6/parts.py. Restart: cd r6; setsid nohup nice -n 5 bash pipe104.sh > pipe104.out 2>&1 &
SC=/tmp/claude-0/s/673045013810/scratchpad; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 APPROACH_GAP_COST=0; cd /home/user/aac-says-fly
live() { h=2026-12-06T$1; s=$2; o=$SC/r6/live_new/room_${h}_$s; [ -s $o.json ] && return
  .venv/bin/python -m approach.live.shadow refly --out $SC/shadow_hours/$h --feed data/raw/live/egkk/$h.jsonl --seed $s --save $o.session.json > $o.log 2>&1; tail -1 $o.log | grep '^{' > $o.json
  echo "no shortfall counted $h crews $s: $(python3 -c "
import json; r=json.load(open('$o.json')); print({k: r.get(k) for k in ('landed','separation_losses','losses_with_departures','losses_with_others','close_traffic_133','go_arounds','minutes_per_arrival')})" 2>&1 | tail -1)" >> $SC/r6/pipe.log; }
(live 1555 2; live 1555 1; live 1155 1) & (live 1555 3; live 1555 4; live 1155 3; live 1155 4; live 1155 2) & wait; echo "no shortfall counted: done" >> $SC/r6/pipe.log
