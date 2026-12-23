#!/bin/bash
# The five hours in which a pair landed inside its spacing with the guide and the departure rule, flown again the same with everything kept (r3/kept/<hour>.jsonl), to see how.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1 ROOT=/home/user/aac-yield-fly J_KEEP=$SC/kept
export J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1"
one() { J_KEEP_NAME=$1 $PY gate.py keep_levels /home/user/aac-order/runs/pupil/pupil_64_trial.pt $1 $(($1 + 1)) plain --traffic-margin > logs/gate_keep_levels_$1.log 2>&1; echo "kept: hour $1 flown" >> pipe.log; }
one 7 & sleep 5; one 8 & sleep 5; one 31 & sleep 5; (one 67; one 223) & wait; echo "kept: all five hours" >> pipe.log
