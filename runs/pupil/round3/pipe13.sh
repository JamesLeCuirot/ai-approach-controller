#!/bin/bash
# After seen_ahead and std_fore are done on the 36 hours (pipe12's first half; its second half, seen_std, comes last here): two cures for the losses with
# traffic left, both without foresight and with traffic seen as on radar: seen_drawn (each copy has the others go one likely way), seen_margin (the middle
# way, and within half a mile and 300 ft of a loss counts as one in a copy).
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 ROOT=/home/user/aac-draw-fly J_TRACE=1 J_SEEN=120
STD=/home/user/aac-order/runs/pupil/pupil_64_trial.pt
until grep -q "seen_ahead and std_fore done on 36 hours" pipe.log; do pgrep -f "bash pipe12.sh" > /dev/null || { nohup bash pipe12.sh > pipe12.out 2>&1 & }; sleep 10; done
pkill -f "bash pipe12.sh"; sleep 1; pkill -f "gate.py seen_std"; sleep 1; rm -f gated/*/plain/*.busy
one() { n=$1; k=$2; shift 2; $PY gate.py $n $STD $k $((k + 1)) plain "$@" > logs/gate_${n}_$k.log 2>&1; }
two() { J_AHEAD=drawn one seen_drawn $1; J_AHEAD=learnt one seen_margin $1 --traffic-margin; }
q() { n=0; for k in "$@"; do two $k; n=$((n + 1)); [ $((n % 5)) = 0 ] && echo "cures: hour $k done" >> pipe.log; done; }
A="16 1 6 0 2 4 12 14 18 20 22 10 67 217 223 8 136 188 210"; B="11 9 3 5 7 13 15 17 19 21 23 91 201 31 151 159 212"
q $A & q $B & wait; echo "seen_drawn and seen_margin done on 36 hours" >> pipe.log
r() { for k in "$@"; do one seen_std $k; done; }
r $A & r $B & wait; echo "pipe13 done" >> pipe.log
