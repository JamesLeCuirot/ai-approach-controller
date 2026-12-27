#!/bin/bash
# The busier live hour with the wake spacing put right (APPROACH_WAKE_OFFICIAL=1), from aac-wake-fly, crews 1-4: the standard of 25 December (wstd), the extra room and stepping in (wroom), and that with the shortfall
# counted without a limit, the standard of 27 December (wprop). r6/live_new/w*_*. Compare: python3 r6/parts.py wstd wroom wprop; r6/live_gaps.py. Restart: cd r6; setsid nohup nice -n 5 bash pipe108.sh > pipe108.out 2>&1 &
SC=/tmp/claude-0/s/673045013810/scratchpad; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 APPROACH_WAKE_OFFICIAL=1; cd /home/user/aac-wake-fly
live() { v=$1; h=2026-12-06T$2; s=$3; o=$SC/r6/live_new/${v}_${h}_$s; [ -s $o.json ] && return
  case $v in wstd) export APPROACH_GUIDE_ROOM_NM= APPROACH_GUIDE_STEPS_IN_S= APPROACH_GAP_COST=0 ;; wroom) export APPROACH_GUIDE_ROOM_NM=1 APPROACH_GUIDE_STEPS_IN_S=120 APPROACH_GAP_COST=0 ;; wprop) export APPROACH_GUIDE_ROOM_NM=1 APPROACH_GUIDE_STEPS_IN_S=120 APPROACH_GAP_COST=3 ;; esac
  .venv/bin/python -m approach.live.shadow refly --out $SC/shadow_hours/$h --feed data/raw/live/egkk/$h.jsonl --seed $s --save $o.session.json > $o.log 2>&1; tail -1 $o.log | grep '^{' > $o.json
  echo "wake put right, $v $h crews $s: $(python3 -c "
import json; r=json.load(open('$o.json')); print({k: r.get(k) for k in ('landed','separation_losses','losses_with_departures','losses_with_others','close_traffic_133','go_arounds','gaps_inside_minimum','minutes_per_arrival')})" 2>&1 | tail -1)" >> $SC/r6/pipe.log; }
(for s in 1 2 3 4; do live wroom 1555 $s; done) & (for s in 1 2 3 4; do live wprop 1555 $s; done) & (for s in 1 2 3 4; do live wstd 1555 $s; done) & wait; echo "wake put right: done" >> $SC/r6/pipe.log
