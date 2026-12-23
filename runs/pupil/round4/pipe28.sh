#!/bin/bash
# The two surprise hours in which the guide cost the most time (closed runway 301: 27.3 minutes an arrival; emergency 312: 21.3), flown again the same with everything kept, with
# the proposed standard and without the guide (r3/kept_sur/<arm>_<surprise>_<hour>.jsonl), to see how. After pipe27.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; NET=/home/user/aac-order/runs/pupil/pupil_64_trial.pt; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 J_TRACE=1 J_SEEN=120 J_AHEAD=learnt ROOT=/home/user/aac-yield-fly J_KEEP=$SC/kept_sur
while pgrep -f "bash pipe27.sh" > /dev/null; do sleep 15; done
one() { # <arm> <surprise> <flag> <hour>
  export J_KEEP_NAME=$1_$2_$4; if [ $1 = prop ]; then J_LEVELS=1 J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1" $PY gate.py keepsur_$1_$2 $NET $4 $(($4 + 1)) plain $3 1 --traffic-margin > logs/gate_keepsur_$1_$4.log 2>&1
  else $PY gate.py keepsur_$1_$2 $NET $4 $(($4 + 1)) plain $3 1 > logs/gate_keepsur_$1_$4.log 2>&1; fi; echo "kept: $1 $2 $4" >> pipe.log; }
one prop closed --closures 301 & sleep 5; one blind closed --closures 301 & sleep 5; one prop emergency --emergencies 312 & sleep 5; one blind emergency --emergencies 312 & wait; echo "kept: all four surprise flights" >> pipe.log
