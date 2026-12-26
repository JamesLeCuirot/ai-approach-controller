#!/bin/bash
# Quick new hours (as pipe90: the network alone with the guide, 48 hours, each pair's closest place kept), one version each: more room from traffic a minute ahead (1 and 2 NM), and arrivals kept no lower than
# real ones fly (floors of 6,500 and of 9,000 ft or more). r3/near_room1, near_room2, near_high65, near_high9. Compare: python3 r6/nearmap.py <version>; python3 r6/quick.py. Restart: rm r3/near_*/*.busy; again.
SC=/tmp/claude-0/s/673045013810/scratchpad; cd $SC/r3; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 W_ROOT=/home/user/aac-close-fly W_HOURS=$SC/r6/newhours.json; B="APPROACH_DEP_LEVELS=1 APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60"
one() { mkdir -p $1; for n in 1 2; do W_OUT=$1 W_ENV="$B $2" /home/user/aac-order/.venv/bin/python where6.py 0 0 > $1/log$n.txt 2>&1 & done; wait; echo "quick new hours, $1: $(ls $1/[0-9]*.json | wc -l) of 48" >> $SC/r6/pipe.log; }
(one near_room1 "APPROACH_GUIDE_ROOM_NM=1"; one near_high65 "APPROACH_REAL_FLOORS=6500") & (one near_room2 "APPROACH_GUIDE_ROOM_NM=2"; one near_high9 "APPROACH_REAL_FLOORS=9000") & wait; echo "quick versions done" >> $SC/r6/pipe.log
