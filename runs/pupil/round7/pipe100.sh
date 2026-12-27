#!/bin/bash
# The version recommended with a pair's shortfall counted in the look-ahead (APPROACH_GAP_COST=3: 3 more for each mile inside its spacing), on the 30 surprise hours and the 48 new ones, beside sur98_two and new_two
# (flown). gated/sur98_cost_*, new_cost. From aac-cost-fly. Compare: python3 r6/cost.py. Restart: rm r3/gated/{sur98_cost_*,new_cost}/*/*.busy; cd r6; setsid nohup bash pipe100.sh > pipe100.out 2>&1 &
SC=/tmp/claude-0/s/673045013810/scratchpad; cd $SC/r3; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 ROOT=/home/user/aac-cost-fly J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1
export J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60 APPROACH_GUIDE_ROOM_NM=1 APPROACH_GUIDE_STEPS_IN_S=120 APPROACH_GAP_COST=3"
one() { # <surprise or none> <session>
  case $1 in closed) more="--closures 1"; k=plain ;; rate) more="--rates 1"; k=plain ;; emergency) more="--emergencies 1"; k=plain ;; storms) more="--storms 2 --crews-avoid"; k=plain ;; change) more=""; k=change ;; none) more=""; k=plain ;; esac
  [ $1 = none ] && n=new_cost || n=sur98_cost_$1; mkdir -p gated/$n/$k; { [ -f gated/$n/$k/$2.json ] || [ -f gated/$n/$k/$2.json.busy ]; } && return
  while [ $(ls gated/sur98_cost_*/*/*.busy gated/new_cost/*/*.busy 2>/dev/null | wc -l) -ge 4 ]; do sleep 3; done
  ($PY gate.py $n /home/user/aac-order/runs/pupil/pupil_64_trial.pt $2 $(($2 + 1)) $k $more --traffic-margin > logs/gate_${n}_$2.log 2>&1; c=$(ls gated/sur98_cost_*/*/*.json gated/new_cost/*/*.json 2>/dev/null | wc -l); [ $((c % 13)) = 0 ] && echo "gap cost: $c of 78 hours" >> ../r6/pipe.log) & sleep 10; }
one storms 440
for j in $(python3 -c "import json; print(*[f'{a}:{b}' for a, b in json.load(open('$SC/r6/surprises98.json'))], *[f'none:{h}' for h in json.load(open('$SC/r6/newhours.json'))])"); do one ${j%:*} ${j#*:}; done
while [ $(ls gated/sur98_cost_*/*/*.busy gated/new_cost/*/*.busy 2>/dev/null | wc -l) -gt 0 ]; do sleep 3; done; echo "gap cost done: $(ls gated/sur98_cost_*/*/*.json gated/new_cost/*/*.json | wc -l) of 78 hours" >> ../r6/pipe.log
