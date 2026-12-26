#!/bin/bash
# After pipe94: hours in which the version with 1 NM more room had a go-around, flown again with every place and instruction kept (r3/kept/<hour>_room.jsonl, and the standard beside it, <hour>_stdr.jsonl): why.
# Restart: cd r6; setsid nohup bash pipe95.sh > pipe95.out 2>&1 &
SC=/tmp/claude-0/s/673045013810/scratchpad; cd $SC/r3; while pgrep -f "^bash pipe94.sh" > /dev/null; do sleep 5; done
export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 ROOT=/home/user/aac-close-fly J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1 J_KEEP=$SC/r3/kept; B="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60"
one() { J_KEEP_NAME=$2_$1 J_SET="$B $3" /home/user/aac-order/.venv/bin/python gate.py keep_$1 /home/user/aac-order/runs/pupil/pupil_64_trial.pt $2 $(($2 + 1)) plain --traffic-margin > logs/gate_keep_$1_$2.log 2>&1; echo "hour $2 kept ($1): $(python3 -c "import json; r=json.load(open('gated/keep_$1/plain/$2.json')); print(r['go_arounds'], 'go-arounds')")" >> ../r6/pipe.log; }
R="APPROACH_GUIDE_ROOM_NM=1"; (one room 427 "$R"; one room 435 "$R") & (one room 433 "$R"; one room 507 "$R") & (one room 447 "$R"; one stdr 447 "") & (one room 510 "$R"; one stdr 507 "") & wait; echo "go-around hours kept" >> ../r6/pipe.log
