#!/bin/bash
# First the whole suite on 50c27ba in four parts (aac-lapse-fly). Then quick hours (the network alone with the guide, 1 NM more room), the 48 new hours and the 80 others: the traffic's spread of heights allowed for
# over 120 s and 210 s instead of 60 (the losses left are often a height guessed 800 ft or more out), and half a mile more room again (1.5 NM). r3/near_<v>, near80_<v>: room1s120, room1s210, room15.
# Compare: python3 r6/quick.py near_room1 near_room1s120 ...; quick.py 80 near80_... Restart: rm r3/near*_*/*.busy; cd r6; setsid nohup bash pipe97.sh > pipe97.out 2>&1 &
SC=/tmp/claude-0/s/673045013810/scratchpad; PY=/home/user/aac-order/.venv/bin/python
if [ ! -f $SC/r6/suite97.done ]; then cd /home/user/aac-lapse-fly; n=0
  for part in "tests/test_pupil.py" "tests/test_other_traffic.py $(tr '\n' ' ' < $SC/part0.txt)" "$(tr '\n' ' ' < $SC/part1.txt)" "$(tr '\n' ' ' < $SC/part2.txt)"; do $PY -m pytest -q $part > $SC/r6/suite97_$n.txt 2>&1 & n=$((n + 1)); done; wait
  echo "$(date -u '+%F %T') suite on 50c27ba, four parts: $(tail -qn 1 $SC/r6/suite97_?.txt | tr '\n' ';') $(grep -hE '^(FAILED|ERROR)' $SC/r6/suite97_?.txt | head -3 | cut -c1-150)" | tee -a $SC/suites.log >> $SC/r6/pipe.log; touch $SC/r6/suite97.done; fi
cd $SC/r3; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 W_ROOT=/home/user/aac-lapse-fly; B="APPROACH_DEP_LEVELS=1 APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1"
one() { mkdir -p $1; for n in 1 2 3 4; do W_OUT=$1 W_ENV="$B $2" $PY where6.py ${3:-0 0} > $1/log$n.txt 2>&1 & done; wait; echo "quick, $1: $(ls $1/[0-9]*.json | wc -l) hours" >> $SC/r6/pipe.log; }
for v in "room1s120 APPROACH_GUIDE_ROOM_NM=1 APPROACH_GUIDE_SPREAD_S=120" "room1s210 APPROACH_GUIDE_ROOM_NM=1 APPROACH_GUIDE_SPREAD_S=210" "room15 APPROACH_GUIDE_ROOM_NM=1.5 APPROACH_GUIDE_SPREAD_S=60"; do set -- $v; (export W_HOURS=$SC/r6/newhours.json; one near_$1 "$2 $3"); one near80_$1 "$2 $3" "24 104"; done; echo "quick versions done" >> $SC/r6/pipe.log
