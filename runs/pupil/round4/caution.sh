#!/bin/bash
# Today's network alone with the guide (pairs 120 s), shown each gap ahead 0.4 and 0.8 NM smaller than it is (fly's --caution), on the 80 judging hours; beside guide2_p120.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 W_ROOT=/home/user/aac-guide2-fly W_ENV="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120"
for c in 0.4 0.8; do mkdir -p guide_c$c; ( W_OUT=guide_c$c W_CAUTION=$c nice -n 5 /home/user/aac-order/.venv/bin/python where5.py 24 104 > guide_c$c/log.txt 2>&1; echo "guide with caution $c: $(ls guide_c$c/[0-9]*.json | wc -l) of 80 hours flown" >> pipe.log ) & done; wait
