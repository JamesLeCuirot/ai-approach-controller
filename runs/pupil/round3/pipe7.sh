#!/bin/bash
# every change at every look with trouble, 12 fresh crews each (duel2.py): two queues, plain and change hours in turn
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 ROOT=/home/user/aac-r3-fly
STD=/home/user/aac-order/runs/pupil/pupil_64_trial.pt
q() { for k in "$@"; do for kind in plain change; do $PY duel2.py $STD $k $((k + 1)) $kind > logs/all_${kind}_$k.log 2>&1; done; echo "every change, hours $k done: $(cat all/*.jsonl | wc -l) looks" >> pipe.log; done; }
q 3 5 7 9 11 13 & q 2 4 6 8 10 12 & wait; echo "pipe7 done" >> pipe.log
