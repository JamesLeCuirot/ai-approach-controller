#!/bin/bash
# n2: only the eyes taught (the rest of the network as it is), once 250 training hours are collected in r4/both; then alone on the 80 judging hours without the guide, and with it.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 W_ROOT=/home/user/aac-eyes2-fly
until [ $(ls r4/both/*.json 2>/dev/null | wc -l) -ge 250 ]; do sleep 30; done
nice -n 8 $PY r4/learn4.py $SC/r4/n2.pt --data both --epochs 20 --lr 1e-3 --threads 1 > r4/n2.log 2>&1 && echo "n2 (only its eyes) taught: $(tail -1 r4/n2.log | cut -c1-260)" >> pipe.log || { echo "teaching n2 failed" >> pipe.log; exit 1; }
export W_NET=$SC/r4/n2.pt; mkdir -p guide_n2_alone guide_n2_guided
W_OUT=guide_n2_alone nice -n 8 $PY where4.py 24 104 > guide_n2_alone/log.txt 2>&1; echo "n2 alone, no guide: flown on 80 hours" >> pipe.log
W_OUT=guide_n2_guided W_ENV="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120" nice -n 8 $PY where4.py 24 104 > guide_n2_guided/log.txt 2>&1; echo "n2 with the guide: flown on 80 hours" >> pipe.log
