#!/bin/bash
# As pipe14, with the level told from where the arrival will be in the next minute (66702c9); pipe14 flew four hours, kept as lev1_margin. Traced: every loss with a departure without foresight was with one the simulated departure controller had
# stopped, three of four within 1,000 ft of the arrival. lev_margin: seen_margin with departures stopped at a level 1,000 ft clear (APPROACH_DEP_LEVELS), from
# /home/user/aac-lev2-fly. Then the rest of seen_margin, hour by hour beside it. seen_drawn stopped where it had got to (no better than seen_margin). Then seen_std.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 J_TRACE=1 J_SEEN=120
STD=/home/user/aac-order/runs/pupil/pupil_64_trial.pt
sleep 6
one() { a=$1; h=$2; shift 2; $PY gate.py $a $STD $h $((h + 1)) plain "$@" > logs/gate_${a}_$h.log 2>&1; }
two() { J_LEVELS=1 J_AHEAD=learnt ROOT=/home/user/aac-lev2-fly one lev_margin $1 --traffic-margin; J_AHEAD=learnt ROOT=/home/user/aac-draw-fly one seen_margin $1 --traffic-margin; }
q() { c=0; for k in "$@"; do two $k; c=$((c + 1)); [ $((c % 5)) = 0 ] && echo "levels: hour $k done" >> pipe.log; done; }
A="13 16 1 6 0 2 4 12 14 18 20 22 10 67 217 223 8 136"; B="11 7 9 3 5 15 17 19 21 23 91 201 31 151 159 212 210 188"
q $A & q $B & wait; echo "lev_margin and seen_margin done on 36 hours" >> pipe.log
r() { for k in "$@"; do ROOT=/home/user/aac-draw-fly one seen_std $k; done; }
r $A & r $B & wait; echo "pipe15 done" >> pipe.log
