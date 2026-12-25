#!/bin/bash
# In the wider world, with the look-ahead, the 36 judging hours (beside gated/wide, the standard): the guide's three options of 26 December, from aac-guide3-fly. Arm "firm": it steps in where a loss with the
# traffic is foreseen within 120 s, sticks to what it said for 60 s, and keeps 1 NM more room a minute ahead. Four hours at once; the six hours with a loss first. Skips what is there; rm gated/firm/plain/*.busy
# before a restart. Log r6/pipe.log. After pipe60.
SC=/tmp/claude-0/s/673045013810/scratchpad; cd $SC/r3; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore ROOT=/home/user/aac-guide3-fly J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1
while pgrep -f "^bash pipe60.sh" > /dev/null; do sleep 5; done
arm() { a=$1; export J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60 $2"; G=gated/$a/plain; mkdir -p $G
  for h in 20 6 18 23 91 10 11 12 4 8 31 67 13 9 16 1 7 0 3 5 2 14 15 17 19 22 21 217 201 223 151 136 159 212 210 188; do while [ $(ls $G/*.busy 2>/dev/null | wc -l) -ge ${N:-4} ]; do sleep 3; done; { [ -f $G/$h.json ] || [ -f $G/$h.json.busy ]; } && continue
    (OMP_NUM_THREADS=1 $PY gate.py $a /home/user/aac-order/runs/pupil/pupil_64_trial.pt $h $((h + 1)) plain --traffic-margin > logs/gate_${a}_$h.log 2>&1; n=$(ls $G/*.json | wc -l); [ $((n % 6)) = 0 ] && echo "$a: $n of 36 hours" >> ../r6/pipe.log) & sleep 12; done
  while [ $(ls $G/*.busy 2>/dev/null | wc -l) -gt 0 ]; do sleep 3; done; echo "$a done: $(ls $G/*.json | wc -l) of 36 hours" >> ../r6/pipe.log; }
arm firm "APPROACH_GUIDE_STEPS_IN_S=120 APPROACH_GUIDE_STICKS_S=60 APPROACH_GUIDE_ROOM_NM=1"
