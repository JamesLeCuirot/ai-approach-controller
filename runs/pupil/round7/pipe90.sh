#!/bin/bash
# The quick way to judge closeness to departures and other traffic: the network alone with the guide on the 48 new hours, each pair's closest place kept (r3/near_std). From aac-close-fly.
# Restart: rm r3/near_std/*.busy; cd r6; setsid nohup bash pipe90.sh > pipe90.out 2>&1 &
SC=/tmp/claude-0/s/673045013810/scratchpad; cd $SC/r3; mkdir -p near_std; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 W_ROOT=/home/user/aac-close-fly W_OUT=near_std W_HOURS=$SC/r6/newhours.json W_ENV="APPROACH_DEP_LEVELS=1 APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60"
for n in 1 2 3; do /home/user/aac-order/.venv/bin/python where6.py 0 0 > near_std/log$n.txt 2>&1 & done; wait; echo "quick new hours: $(ls near_std/[0-9]*.json | wc -l) of 48" >> $SC/r6/pipe.log
