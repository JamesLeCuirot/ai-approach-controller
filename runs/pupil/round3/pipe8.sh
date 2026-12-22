#!/bin/bash
# the new networks WITH the look-ahead, beside today's: the 14 hours any of them jammed alone, then hours 0-23; paired hour by hour
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 ROOT=/home/user/aac-r3-fly
STD=/home/user/aac-order/runs/pupil/pupil_64_trial.pt
q() { for k in "$@"; do for arm in std a1 b1; do net=$SC/$arm.pt; [ $arm = std ] && net=$STD; $PY gate.py $arm $net $k $((k + 1)) plain > logs/gate_${arm}_$k.log 2>&1; done; [ $((k % 4)) = 0 ] && echo "gated hour $k" >> pipe.log; done; }
q 223 201 10 31 91 159 210 & q 67 136 151 217 8 188 212 & wait; echo "gate: the jam hours done" >> pipe.log
q 0 2 4 6 9 12 14 16 18 20 22 & q 1 3 5 7 11 13 15 17 19 21 23 & wait; echo "pipe8 done" >> pipe.log
