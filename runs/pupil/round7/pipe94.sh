#!/bin/bash
# The 48 new hours (as pipe80) with the look-ahead: the guide keeping 1 NM more room from departures and other traffic a minute ahead ("new_room1"), and that with the guide stepping in over the look-ahead within 120 s of a loss with traffic ("new_two"), beside new_std. First the last quick version on the 80 other hours.
# 48 ordinary hours that share no real traffic with any flown so far (newhours.py), with the look-ahead: the standard ("new_std") beside it with arrivals kept no lower than real ones fly where that is
# 6,500 ft or more ("new_high", APPROACH_REAL_FLOORS=6500), turn about, four at a time, with close calls with other traffic counted. From aac-close-fly (db1c3ee). First: waits for the check flights, then the
# whole suite in four parts. Skips what is there; rm gated/new_*/*/*.busy before a restart. Log r6/pipe.log.
SC=/tmp/claude-0/s/673045013810/scratchpad; PY=/home/user/aac-order/.venv/bin/python; NET=/home/user/aac-order/runs/pupil/pupil_64_trial.pt
if [ ! -f $SC/r6/suite80.done ]; then cd /home/user/aac-close-fly; n=0
  for part in "tests/test_pupil.py" "tests/test_other_traffic.py $(tr '\n' ' ' < $SC/part0.txt)" "$(tr '\n' ' ' < $SC/part1.txt)" "$(tr '\n' ' ' < $SC/part2.txt)"; do $PY -m pytest -q $part > $SC/r6/suite80_$n.txt 2>&1 & n=$((n + 1)); done; wait
  echo "$(date -u '+%F %T') suite on db1c3ee, four parts: $(tail -qn 1 $SC/r6/suite80_?.txt | tr '\n' ';') $(grep -hE '^(FAILED|ERROR)' $SC/r6/suite80_?.txt | head -3 | cut -c1-150)" | tee -a $SC/suites.log >> $SC/r6/pipe.log; touch $SC/r6/suite80.done; fi
for n in 1 2 3 4; do mkdir -p $SC/r3/near80_room1h9; (cd $SC/r3; PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 W_ROOT=/home/user/aac-close-fly W_OUT=near80_room1h9 W_ENV="APPROACH_DEP_LEVELS=1 APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60 APPROACH_GUIDE_ROOM_NM=1 APPROACH_REAL_FLOORS=9000" $PY where6.py 24 104 > near80_room1h9/log$n.txt 2>&1) & done; wait; echo "quick, near80_room1h9: $(ls $SC/r3/near80_room1h9/[0-9]*.json | wc -l) hours" >> $SC/r6/pipe.log
cd $SC/r3; export PYTHONWARNINGS=ignore ROOT=/home/user/aac-close-fly J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1; B="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60"
one() { # <arm> <session>
  n=new_$1; mkdir -p gated/$n/plain; { [ -f gated/$n/plain/$2.json ] || [ -f gated/$n/plain/$2.json.busy ]; } && return
  case $1 in std) export J_SET="$B" ;; room1) export J_SET="$B APPROACH_GUIDE_ROOM_NM=1" ;; two) export J_SET="$B APPROACH_GUIDE_ROOM_NM=1 APPROACH_GUIDE_STEPS_IN_S=120" ;; esac
  (OMP_NUM_THREADS=1 $PY gate.py $n $NET $2 $(($2 + 1)) plain --traffic-margin > logs/gate_${n}_$2.log 2>&1; c=$(ls gated/new_*/*/*.json | wc -l); [ $((c % 16)) = 0 ] && echo "new hours: $c flights, all versions" >> ../r6/pipe.log) & }
for h in $(python3 $SC/r6/order92.py); do for a in room1 two std; do while [ $(ls gated/new_*/*/*.busy 2>/dev/null | wc -l) -ge 4 ]; do sleep 3; done; one $a $h; sleep 10; done; done
while [ $(ls gated/new_*/*/*.busy 2>/dev/null | wc -l) -gt 0 ]; do sleep 3; done; echo "new hours done: $(ls gated/new_*/*/*.json | wc -l) flights, all versions" >> ../r6/pipe.log
