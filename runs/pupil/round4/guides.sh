#!/bin/bash
# When guide_known has its 80 hours: the second version of the guide (dd: sees what has just been told) alone, then with pairs of arrivals looked at 60 and 120 s ahead.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; export OMP_NUM_THREADS=1 PYTHONWARNINGS=ignore W_ROOT=/home/user/aac-guide2-fly
while pgrep -f "where3.py 24 104" > /dev/null; do sleep 5; done
for x in "guide2 0" "guide2_p60 60" "guide2_p120 120"; do set -- $x; mkdir -p $1; ( W_OUT=$1 W_ENV="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=$2" nice -n 10 /home/user/aac-order/.venv/bin/python where3.py 24 104 > $1/log.txt 2>&1; echo "network alone: $1 flown" >> pipe.log ) & done; wait
