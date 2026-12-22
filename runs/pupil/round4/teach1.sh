#!/bin/bash
# The first network with eyes (n1): taught on the lessons collected by now; then flown alone on the 80 judging hours without the guide, and with it.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 W_ROOT=/home/user/aac-eyes-fly
nice -n 8 $PY r4/learn4.py $SC/r4/n1.pt --data pairs120 --epochs 12 --threads 1 > r4/n1.log 2>&1 && echo "first network with eyes taught: $(tail -1 r4/n1.log | cut -c1-260)" >> pipe.log || { echo "teaching n1 failed" >> pipe.log; exit 1; }
export W_NET=$SC/r4/n1.pt; mkdir -p guide_n1_alone guide_n1_guided
W_OUT=guide_n1_alone nice -n 8 $PY where4.py 24 104 > guide_n1_alone/log.txt 2>&1; echo "n1 alone, no guide: flown on 80 hours" >> pipe.log
W_OUT=guide_n1_guided W_ENV="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120" nice -n 8 $PY where4.py 24 104 > guide_n1_guided/log.txt 2>&1; echo "n1 with the guide: flown on 80 hours" >> pipe.log
