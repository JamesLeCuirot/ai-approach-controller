#!/bin/bash
# guide_final: guide_levels (guide, pairs 120 s, the look-ahead's answers left alone, the departure rule) with the early slow-down on the final (APPROACH_FINAL_ROOM_NM=0.2), on the
# same 36 hours, four at once; first the hours in which a pair landed too close or separation was lost.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1 ROOT=/home/user/aac-final-fly
export J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_FINAL_ROOM_NM=0.2"; ALL="7 8 31 23 4 9 14 18 67 223 11 12 13 16 1 6 0 3 5 2 15 17 20 19 22 21 10 91 217 201 136 151 159 212 210 188"
line() { for h in $ALL; do { [ -f gated/guide_final/plain/$h.json ] || [ -f gated/guide_final/plain/$h.json.busy ]; } && continue; $PY gate.py guide_final /home/user/aac-order/runs/pupil/pupil_64_trial.pt $h $((h + 1)) plain --traffic-margin > logs/gate_guide_final_$h.log 2>&1; n=$(ls gated/guide_final/plain/*.json | wc -l); [ $((n % 8)) = 0 ] && echo "guide_final: $n of 36 hours" >> pipe.log; done; }
mkdir -p gated/guide_final/plain; for i in 1 2 3 4; do line & sleep 7; done; wait; echo "guide_final done: $(ls gated/guide_final/plain/*.json | wc -l) of 36 hours" >> pipe.log
