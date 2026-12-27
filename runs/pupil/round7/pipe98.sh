#!/bin/bash
# The surprises in the wider world, with the look-ahead: 30 hours, six each with a closed runway, a landing rate, an emergency, storms and a runway change (surprises98.json: hours the versions were not chosen on for
# surprises; 12 of them share no traffic with any flown), the standard ("sur98_std") beside the version recommended ("sur98_two": 1 NM more room, stepping in). From aac-lapse-fly (50c27ba), turn about, four at
# a time. Compare: python3 r6/sur98.py. Restart: rm r3/gated/sur98_*/*/*.busy; cd r6; setsid nohup bash pipe98.sh > pipe98.out 2>&1 &
SC=/tmp/claude-0/s/673045013810/scratchpad; cd $SC/r3; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 ROOT=/home/user/aac-lapse-fly J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1
B="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60"
one() { # <arm> <surprise> <session>
  case $2 in closed) more="--closures 1"; k=plain ;; rate) more="--rates 1"; k=plain ;; emergency) more="--emergencies 1"; k=plain ;; storms) more="--storms 2 --crews-avoid"; k=plain ;; change) more=""; k=change ;; esac
  n=sur98_$1_$2; mkdir -p gated/$n/$k; { [ -f gated/$n/$k/$3.json ] || [ -f gated/$n/$k/$3.json.busy ]; } && return
  if [ $1 = two ]; then export J_SET="$B APPROACH_GUIDE_ROOM_NM=1 APPROACH_GUIDE_STEPS_IN_S=120"; else export J_SET="$B"; fi
  ($PY gate.py $n /home/user/aac-order/runs/pupil/pupil_64_trial.pt $3 $(($3 + 1)) $k $more --traffic-margin > logs/gate_${n}_$3.log 2>&1; c=$(ls gated/sur98_*/*/*.json | wc -l); [ $((c % 10)) = 0 ] && echo "surprises: $c of 60 flights" >> ../r6/pipe.log) & }
for j in $(python3 -c "import json; print(*[f'{a}:{b}' for a, b in json.load(open('$SC/r6/surprises98.json'))])"); do for a in std two; do while [ $(ls gated/sur98_*/*/*.busy 2>/dev/null | wc -l) -ge 4 ]; do sleep 3; done; ls gated/sur98_${a}_${j%:*}/*/${j#*:}.json > /dev/null 2>&1 && continue; one $a ${j%:*} ${j#*:}; sleep 10; done; done
while [ $(ls gated/sur98_*/*/*.busy 2>/dev/null | wc -l) -gt 0 ]; do sleep 3; done; echo "surprises done: $(ls gated/sur98_*/*/*.json | wc -l) of 60 flights" >> ../r6/pipe.log
