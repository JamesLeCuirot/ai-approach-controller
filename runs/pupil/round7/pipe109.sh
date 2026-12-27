#!/bin/bash
# The 40 of round 7's 78 hours on RECAT-EU days with the wake spacing put right (APPROACH_WAKE_OFFICIAL=1), from aac-wake-fly, hour by hour for three versions: the standard of 25 December (wstd), the extra room and stepping
# in (wroom), the standard of 27 December (wprop). gated/sur98_<v>_<kind>, new_<v>. The other 38 hours fly as they did. Compare: python3 r6/wake40.py. Restart: rm r3/gated/{sur98_w*,new_w*}/*/*.busy; cd r6;
# (every setting written out: what is left out takes the new standard's default). setsid nohup nice -n 5 bash pipe109.sh > pipe109.out 2>&1 &
SC=/tmp/claude-0/s/673045013810/scratchpad; PY=/home/user/aac-order/.venv/bin/python; cd $SC/r3; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 ROOT=/home/user/aac-wake-fly J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1
B="APPROACH_WAKE_OFFICIAL=1 APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60"
hour() { # <version> <surprise or none> <session>
  case $2 in closed) more="--closures 1"; k=plain ;; rate) more="--rates 1"; k=plain ;; emergency) more="--emergencies 1"; k=plain ;; storms) more="--storms 2 --crews-avoid"; k=plain ;; change) more=""; k=change ;; none) more=""; k=plain ;; esac
  case $1 in wstd) x=" APPROACH_GUIDE_ROOM_NM= APPROACH_GUIDE_STEPS_IN_S= APPROACH_GAP_COST=0" ;; wroom) x=" APPROACH_GUIDE_ROOM_NM=1 APPROACH_GUIDE_STEPS_IN_S=120 APPROACH_GAP_COST=0" ;; wprop) x=" APPROACH_GUIDE_ROOM_NM=1 APPROACH_GUIDE_STEPS_IN_S=120 APPROACH_GAP_COST=3" ;; esac
  [ $2 = none ] && n=new_$1 || n=sur98_$1_$2; mkdir -p gated/$n/$k; { [ -f gated/$n/$k/$3.json ] || [ -f gated/$n/$k/$3.json.busy ]; } && return
  while [ $(ls gated/sur98_w*/*/*.busy gated/new_w*/*/*.busy 2>/dev/null | wc -l) -ge 4 ]; do sleep 3; done
  (J_SET="$B$x" $PY gate.py $n /home/user/aac-order/runs/pupil/pupil_64_trial.pt $3 $(($3 + 1)) $k $more --traffic-margin > logs/gate_${n}_$3.log 2>&1; c=$(ls gated/sur98_w*/*/*.json gated/new_w*/*/*.json 2>/dev/null | wc -l); [ $((c % 15)) = 0 ] && echo "wake put right: $c of 120 flights" >> ../r6/pipe.log) & sleep 10; }
for j in $(python3 -c "import json; print(*[f'{a}:{b}' for a, b in json.load(open('$SC/r6/recat78.json'))])"); do for v in wstd wroom wprop; do hour $v ${j%:*} ${j#*:}; done; done
wait; echo "wake put right done: $(ls gated/sur98_w*/*/*.json gated/new_w*/*/*.json | wc -l) of 120 flights" >> ../r6/pipe.log
