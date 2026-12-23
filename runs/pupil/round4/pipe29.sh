#!/bin/bash
# Network alone with the guide (pairs 120 s) on the 80 judging hours, a turn's extra miles counted (APPROACH_GUIDE_MILES 1 and 2); beside guide_now (the same without). First two
# hours of the new code with the option off, which must equal guide_now.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 W_ROOT=/home/user/aac-miles-fly; G="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120"
one() { mkdir -p $1; W_OUT=$1 W_ENV="$2" nice -n 5 /home/user/aac-order/.venv/bin/python where5.py $3 $4 > $1/log.txt 2>&1; echo "network alone, $1: $(ls $1/[0-9]*.json | wc -l) hours" >> pipe.log; }
one guide_check "$G" 30 32 & one guide_miles1 "$G APPROACH_GUIDE_MILES=1" 24 104 & one guide_miles2 "$G APPROACH_GUIDE_MILES=2" 24 104 & wait; echo "guide counting miles: quick hours done" >> pipe.log
