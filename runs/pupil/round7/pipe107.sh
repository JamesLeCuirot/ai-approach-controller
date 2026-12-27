#!/bin/bash
# The new standard counting a pair's shortfall only behind a heavier aircraft (APPROACH_GAP_COST_HEAVIER=1, no limit), from aac-heavy-fly: the two A380 hours (storms 440, rate 596), the busier live hour (crews 1-4),
# the 78 hours of round 7 (gated/sur98_hvy_*, new_hvy), the first live hour ("hvy"). Compare: r6/parts.py std room hvy; r6/cost.py hvy two | hvy std. Restart: rm r3/gated/{sur98_hvy_*,new_hvy}/*/*.busy; cd r6;
# setsid nohup nice -n 5 bash pipe107.sh > pipe107.out 2>&1 &
SC=/tmp/claude-0/s/673045013810/scratchpad; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 ROOT=/home/user/aac-heavy-fly
free() { while [ $(pgrep -fc "python.* (gate.py|-m approach.live.shadow refly)") -ge 4 ]; do sleep 4; done; }
hour() { # <surprise or none> <session>
  cd $SC/r3; case $1 in closed) more="--closures 1"; k=plain ;; rate) more="--rates 1"; k=plain ;; emergency) more="--emergencies 1"; k=plain ;; storms) more="--storms 2 --crews-avoid"; k=plain ;; change) more=""; k=change ;; none) more=""; k=plain ;; esac
  [ $1 = none ] && n=new_hvy || n=sur98_hvy_$1; mkdir -p gated/$n/$k; { [ -f gated/$n/$k/$2.json ] || [ -f gated/$n/$k/$2.json.busy ]; } && return; free
  (export J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1 J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60 APPROACH_GUIDE_ROOM_NM=1 APPROACH_GUIDE_STEPS_IN_S=120 APPROACH_GAP_COST=3 APPROACH_GAP_COST_HEAVIER=1"
   $PY gate.py $n /home/user/aac-order/runs/pupil/pupil_64_trial.pt $2 $(($2 + 1)) $k $more --traffic-margin > logs/gate_${n}_$2.log 2>&1; c=$(ls gated/sur98_hvy_*/*/*.json gated/new_hvy/*/*.json 2>/dev/null | wc -l); { [ $((c % 13)) = 0 ] || [ $1_$2 = storms_440 ] || [ $1_$2 = rate_596 ]; } && echo "behind heavies only: $c of 78 hours$({ [ $1_$2 = storms_440 ] || [ $1_$2 = rate_596 ]; } && python3 -c "
import json; r=json.load(open('gated/$n/$k/$2.json')); print(' | A380 hour $1 $2:', {q: r.get(q) for q in ('landed','gaps_inside_minimum','worst_gap_short_nm','go_arounds','minutes_per_arrival_all')})")" >> ../r6/pipe.log) & sleep 10; }
live() { h=2026-12-06T$1; s=$2; o=$SC/r6/live_new/hvy_${h}_$s; [ -s $o.json ] && return; free
  (cd $ROOT; export APPROACH_GAP_COST_HEAVIER=1; .venv/bin/python -m approach.live.shadow refly --out $SC/shadow_hours/$h --feed data/raw/live/egkk/$h.jsonl --seed $s --save $o.session.json > $o.log 2>&1; tail -1 $o.log | grep '^{' > $o.json
   echo "behind heavies only, live $h crews $s: $(python3 -c "
import json; r=json.load(open('$o.json')); print({k: r.get(k) for k in ('landed','separation_losses','losses_with_departures','losses_with_others','close_traffic_133','go_arounds','minutes_per_arrival')})" 2>&1 | tail -1)" >> $SC/r6/pipe.log) & sleep 10; }
hour storms 440; hour rate 596; for s in 1 2 3 4; do live 1555 $s; done
for j in $(python3 -c "import json; print(*[f'{a}:{b}' for a, b in json.load(open('$SC/r6/surprises98.json'))], *[f'none:{h}' for h in json.load(open('$SC/r6/newhours.json'))])"); do hour ${j%:*} ${j#*:}; done
for s in 1 2 3 4; do live 1155 $s; done
wait; echo "behind heavies only done: $(ls $SC/r3/gated/sur98_hvy_*/*/*.json $SC/r3/gated/new_hvy/*/*.json | wc -l) of 78 hours" >> $SC/r6/pipe.log
