#!/bin/bash
# Today's network on the same 36 hours: with foresight (std_fore); without it but with traffic seen as on radar, its next minutes told from other days
# (seen_ahead); then seen as on radar and taken straight on (seen_std). Losses with traffic traced (J_TRACE). std and std_ahead (unseen) stay as they are.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 ROOT=/home/user/aac-ahead-fly J_TRACE=1
STD=/home/user/aac-order/runs/pupil/pupil_64_trial.pt
one() { $PY gate.py $1 $STD $2 $(($2 + 1)) plain > logs/gate_${1}_$2.log 2>&1; }
two() { J_SEEN=120 J_AHEAD=learnt one seen_ahead $1; J_FORESIGHT=1 one std_fore $1; }
q() { n=0; for k in "$@"; do two $k; n=$((n + 1)); [ $((n % 5)) = 0 ] && echo "seen: hour $k done" >> pipe.log; done; }
A="6 0 2 4 12 14 16 18 20 22 10 67 217 223 8 136 188 210"; B="9 1 3 5 7 11 13 15 17 19 21 23 91 201 31 151 159 212"
q $A & q $B & wait; echo "seen_ahead and std_fore done on 36 hours" >> pipe.log
r() { for k in "$@"; do J_SEEN=120 one seen_std $k; done; }
r $A & r $B & wait; echo "pipe12 done" >> pipe.log
