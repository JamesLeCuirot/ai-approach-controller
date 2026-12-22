#!/bin/bash
# guide_yields: guide_pairs with the look-ahead's own answers left alone (APPROACH_GUIDE_YIELDS=1), on the same 36 hours, four at once; first the eight hours in which a
# pair landed inside its spacing with the guide.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 J_TRACE=1 J_SEEN=120 J_AHEAD=learnt ROOT=/home/user/aac-yield-fly
export J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1"; ALL="4 9 14 18 23 31 91 217 12 10 67 13 16 1 11 7 6 0 3 5 2 15 17 20 19 22 21 201 223 8 151 136 159 212 210 188"
line() { for h in $ALL; do { [ -f gated/guide_yields/plain/$h.json ] || [ -f gated/guide_yields/plain/$h.json.busy ]; } && continue; $PY gate.py guide_yields /home/user/aac-order/runs/pupil/pupil_64_trial.pt $h $((h + 1)) plain --traffic-margin > logs/gate_guide_yields_$h.log 2>&1; n=$(ls gated/guide_yields/plain/*.json | wc -l); [ $((n % 8)) = 0 ] && echo "guide_yields: $n of 36 hours" >> pipe.log; done; }
mkdir -p gated/guide_yields/plain; for i in 1 2 3 4; do line & sleep 7; done; wait; echo "guide_yields done: $(ls gated/guide_yields/plain/*.json | wc -l) of 36 hours" >> pipe.log
