#!/bin/bash
# j.sh <name> <net> <to> [kind] [procs]: the fast judge, so many processes
SC=/tmp/claude-0/s/673045013810/scratchpad; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONWARNINGS=ignore
mkdir -p $SC/r3/logs; for i in $(seq ${5:-3}); do /home/user/aac-order/.venv/bin/python $SC/r3/judge.py $1 $2 0 $3 ${4:-plain} > $SC/r3/logs/judge_$1_${4:-plain}_$i.log 2>&1 & done; wait
