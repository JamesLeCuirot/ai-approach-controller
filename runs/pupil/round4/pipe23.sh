#!/bin/bash
# guide_gap: guide_levels with the look-ahead asking for 0.3 NM more than the minimum gap at landing (APPROACH_GAP_MARGIN_NM=0.3), on the same 36 hours; first the ten in which
# a pair landed too close in any version of the guide. After pipe22's traces.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1 ROOT=/home/user/aac-gap-fly
export J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GAP_MARGIN_NM=0.3"; ALL="7 8 31 4 23 9 14 18 67 91 11 12 13 16 1 6 0 3 5 2 15 17 20 19 22 21 10 217 223 201 136 151 159 212 210 188"

line() { for h in $ALL; do { [ -f gated/guide_gap/plain/$h.json ] || [ -f gated/guide_gap/plain/$h.json.busy ]; } && continue; $PY gate.py guide_gap /home/user/aac-order/runs/pupil/pupil_64_trial.pt $h $((h + 1)) plain --traffic-margin > logs/gate_guide_gap_$h.log 2>&1; n=$(ls gated/guide_gap/plain/*.json | wc -l); [ $((n % 8)) = 0 ] && echo "guide_gap: $n of 36 hours" >> pipe.log; done; }
mkdir -p gated/guide_gap/plain; for i in 1 2 3 4; do line & sleep 7; done; wait; echo "guide_gap done: $(ls gated/guide_gap/plain/*.json | wc -l) of 36 hours" >> pipe.log
