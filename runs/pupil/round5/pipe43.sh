#!/bin/bash
# spread60: the standard of 23 December with the guide allowing for the traffic's spread of heights for 60 s, with the look-ahead, on the 36 judging hours; beside gated/guide_levels (the standard: hours
# 13 and 16 checked equal on this code). From aac-twice-fly. After pipe42. Skips what is there; clear *.busy before a restart.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1 ROOT=/home/user/aac-twice-fly
export J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60"; ALL="11 12 4 8 23 31 67 13 9 16 1 7 6 0 3 5 2 14 15 17 18 20 19 22 21 10 91 217 201 223 151 136 159 212 210 188"
while pgrep -f "bash pipe42.sh" > /dev/null; do sleep 10; done; G=gated/spread60/plain; mkdir -p $G
line() { for h in $ALL; do { [ -f $G/$h.json ] || [ -f $G/$h.json.busy ]; } && continue; $PY gate.py spread60 /home/user/aac-order/runs/pupil/pupil_64_trial.pt $h $((h + 1)) plain --traffic-margin > logs/gate_spread60_$h.log 2>&1; n=$(ls $G/*.json | wc -l); [ $((n % 8)) = 0 ] && echo "spread60: $n of 36 hours" >> ../r5/pipe.log; done; }
for i in 1 2 3 4; do line & sleep 7; done; wait; echo "spread60 done: $(ls $G/*.json | wc -l) of 36 hours" >> ../r5/pipe.log
