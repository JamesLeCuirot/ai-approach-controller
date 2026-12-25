#!/bin/bash
# As pipe50 (its judging hours and live flights), from aac-quick-fly: the same code with the predictor's sums done for all aircraft at once (every number identical, r6/same.py). Three hours in the air at once,
# counting any still flying from pipe50. Restart: rm r3/gated/wide/plain/*.busy; cd r6; setsid nohup bash pipe51.sh > pipe51.out 2>&1 &.
SC=/tmp/claude-0/s/673045013810/scratchpad; cd $SC/r3; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore ROOT=/home/user/aac-quick-fly; G=gated/wide/plain
export J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1 J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60"
ALL="11 12 4 8 23 31 67 13 9 16 1 7 6 0 3 5 2 14 15 17 18 20 19 22 21 10 91 217 201 223 151 136 159 212 210 188"
for h in $ALL; do while [ $(ls $G/*.busy 2>/dev/null | wc -l) -ge 3 ]; do sleep 3; done; { [ -f $G/$h.json ] || [ -f $G/$h.json.busy ]; } && continue
  (OMP_NUM_THREADS=1 $PY gate.py wide /home/user/aac-order/runs/pupil/pupil_64_trial.pt $h $((h + 1)) plain --traffic-margin > logs/gate_wide_$h.log 2>&1; n=$(ls $G/*.json | wc -l); [ $((n % 6)) = 0 ] && echo "wide: $n of 36 hours" >> ../r6/pipe.log) & sleep 12; done
while [ $(ls $G/*.busy 2>/dev/null | wc -l) -gt 0 ]; do sleep 3; done; echo "judging hours done: $(ls $G/*.json | wc -l) of 36" >> ../r6/pipe.log
live() { h=$1; s=$2; o=$SC/r6/live/${h}_$s; [ -s $o.json ] && return; (cd $ROOT; .venv/bin/python -m approach.live.shadow refly --out $SC/shadow_hours/$h --feed data/raw/live/egkk/$h.jsonl --seed $s --save $o.session.json > $o.log 2>&1); tail -1 $o.log | grep '^{' > $o.json
  echo "live $h crews $s: $(python3 -c "
import json; r=json.load(open('$o.json')); print({k: r.get(k) for k in ('landed','separation_losses','losses_with_departures','losses_with_others','go_arounds','gaps_inside_minimum','minutes_per_arrival')})" 2>&1 | tail -1)" >> $SC/r6/pipe.log; }
(live 2026-12-06T1155 1; live 2026-12-06T1555 1) & (live 2026-12-06T1155 2; live 2026-12-06T1555 2) & wait; echo "pipe51 done" >> ../r6/pipe.log
