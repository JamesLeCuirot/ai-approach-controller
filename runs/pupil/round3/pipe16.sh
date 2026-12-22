#!/bin/bash
# floor_margin: seen_margin (learnt, seen 120 s, traffic margin) with the real floors of 6,500 ft or more, on the same 36 hours, from /home/user/aac-floor-fly
# (eeb3765). One line of flights while pipe15 has two; when pipe15 has done lev_margin and seen_margin it is stopped before seen_std (what the predictor alone is
# worth, no longer needed), and a second line starts.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_FLOORS=6500 ROOT=/home/user/aac-floor-fly
STD=/home/user/aac-order/runs/pupil/pupil_64_trial.pt
one() { $PY gate.py floor_margin $STD $1 $(($1 + 1)) plain --traffic-margin > logs/gate_floor_margin_$1.log 2>&1; }
line() { n=0; for h in "$@"; do one $h; n=$((n + 1)); [ $((n % 6)) = 0 ] && echo "floor_margin: hour $h done" >> pipe.log; done; }
A="13 16 1 11 7 9 6 0 3 5 2 4 15 12 14 17 18 20"; B="19 22 21 10 23 67 91 217 201 223 31 8 151 136 159 212 210 188"
line $A & a=$!
( until grep -q "lev_margin and seen_margin done on 36 hours" pipe.log; do sleep 20; done; pkill -f "bash pipe15.sh"; sleep 1; pkill -f "gate.py seen_std"; line $B ) & b=$!
wait $a $b; echo "floor_margin done on 36 hours" >> pipe.log
