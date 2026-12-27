#!/bin/bash
# The two recorded live hours of 6 December in shadow mode, from aac-cost-fly (0be177f): the version proposed (1 NM more room, stepping in, shortfall counted; "prop") with crews 1 to 4, and today's standard ("std") on
# the same code with the same crews. r6/live_new/<version>_<hour>_<crews>.json. Compare: python3 r6/live_new.py. Skips what is there. Restart: cd r6; setsid nohup bash pipe102.sh > pipe102.out 2>&1 &
SC=/tmp/claude-0/s/673045013810/scratchpad; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1; cd /home/user/aac-cost-fly
live() { v=$1; h=$2; s=$3; o=$SC/r6/live_new/${v}_${h}_$s; [ -s $o.json ] && return
  [ $v = prop ] && export APPROACH_GUIDE_ROOM_NM=1 APPROACH_GUIDE_STEPS_IN_S=120 APPROACH_GAP_COST=3 || unset APPROACH_GUIDE_ROOM_NM APPROACH_GUIDE_STEPS_IN_S APPROACH_GAP_COST
  .venv/bin/python -m approach.live.shadow refly --out $SC/shadow_hours/$h --feed data/raw/live/egkk/$h.jsonl --seed $s --save $o.session.json > $o.log 2>&1; tail -1 $o.log | grep '^{' > $o.json
  echo "live $v $h crews $s: $(python3 -c "
import json; r=json.load(open('$o.json')); print({k: r.get(k) for k in ('landed','separation_losses','losses_with_departures','losses_with_others','close_traffic_133','go_arounds','gaps_inside_minimum','minutes_per_arrival')})" 2>&1 | tail -1)" >> $SC/r6/pipe.log; }
A=2026-12-06T1155; B=2026-12-06T1555
(live prop $A 1; live std $A 1; live prop $A 3; live std $A 3) & (live prop $B 1; live std $B 1; live prop $B 3; live std $B 3) & (live prop $A 2; live std $A 2; live prop $A 4; live std $A 4) & (live prop $B 2; live std $B 2; live prop $B 4; live std $B 4) & wait; echo "live flights done" >> $SC/r6/pipe.log
