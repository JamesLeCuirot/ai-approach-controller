#!/bin/bash
# In the wider world, network alone on the 80 judging hours (aac-quick-fly), after pipe51: how far ahead the guide allows for the spread of heights: 60 s (the standard), 120 s, 210 s (the whole look).
# r3/widen_60, widen_120, widen_210; compare with r5/cmp.py. Skips what is there. Restart: cd r6; setsid nohup bash pipe60.sh > pipe60.out 2>&1 &
SC=/tmp/claude-0/s/673045013810/scratchpad; cd $SC/r3; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 W_ROOT=/home/user/aac-quick-fly; G="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1"
while pgrep -f "^bash pipe51.sh" > /dev/null; do sleep 10; done
one() { mkdir -p $1; W_OUT=$1 W_ENV="$2" /home/user/aac-order/.venv/bin/python where5.py 24 104 > $1/log.txt 2>&1; echo "network alone, $1: $(ls $1/[0-9]*.json | wc -l) hours" >> $SC/r6/pipe.log; }
one widen_60 "$G APPROACH_GUIDE_SPREAD_S=60" & one widen_120 "$G APPROACH_GUIDE_SPREAD_S=120" & one widen_210 "$G APPROACH_GUIDE_SPREAD_S=210" & wait; echo "quick hours done" >> $SC/r6/pipe.log
