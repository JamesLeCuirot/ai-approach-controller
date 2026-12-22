#!/bin/bash
# n3: only the eyes taught, every answer counting the same (--even); then alone on the 80 judging hours without the guide, and with it.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 W_ROOT=/home/user/aac-eyes2-fly
nice -n 8 $PY r4/learn4.py $SC/r4/n3.pt --data both --epochs 5 --lr 1e-3 --even --threads 1 > r4/n3.log 2>&1 && echo "n3 (every answer counting the same) taught: $(tail -n 1 r4/n3.log | cut -c1-320)" >> pipe.log || { echo "teaching n3 failed" >> pipe.log; exit 1; }
export W_NET=$SC/r4/n3.pt; mkdir -p guide_n3_alone guide_n3_guided
W_OUT=guide_n3_alone nice -n 8 $PY where4.py 24 104 > guide_n3_alone/log.txt 2>&1; echo "n3 alone, no guide: flown on 80 hours" >> pipe.log
W_OUT=guide_n3_guided W_ENV="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120" nice -n 8 $PY where4.py 24 104 > guide_n3_guided/log.txt 2>&1; echo "n3 with the guide: flown on 80 hours" >> pipe.log
