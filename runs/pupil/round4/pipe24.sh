#!/bin/bash
# Network alone with the guide (pairs 120 s) on the 80 judging hours: as it is on this code, and with the early slow-down on the final (APPROACH_FINAL_ROOM_NM 0 and 0.2).
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 W_ROOT=/home/user/aac-final-fly; G="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120"
one() { mkdir -p $1; W_OUT=$1 W_ENV="$2" nice -n 5 /home/user/aac-order/.venv/bin/python where5.py 24 104 > $1/log.txt 2>&1; echo "network alone, $1: $(ls $1/[0-9]*.json | wc -l) of 80 hours" >> pipe.log; }
one guide_now "$G" & one guide_final0 "$G APPROACH_FINAL_ROOM_NM=0" & one guide_final02 "$G APPROACH_FINAL_ROOM_NM=0.2" & wait
