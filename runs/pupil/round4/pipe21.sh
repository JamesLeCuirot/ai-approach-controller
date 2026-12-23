#!/bin/bash
# guide_levels: guide_yields with the departure rule on top (APPROACH_DEP_LEVELS=1: the simulated departure controller stops a departure 1,000 ft clear of an arrival), on the same
# 36 hours; both losses left with the guide were with departures it had stopped. After the check flights.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1 ROOT=/home/user/aac-yield-fly
export J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1"; ALL="11 12 4 8 23 31 67 13 9 16 1 7 6 0 3 5 2 14 15 17 18 20 19 22 21 10 91 217 201 223 151 136 159 212 210 188"
while pgrep -f "yield_checks.sh" > /dev/null; do sleep 10; done
line() { for h in $ALL; do { [ -f gated/guide_levels/plain/$h.json ] || [ -f gated/guide_levels/plain/$h.json.busy ]; } && continue; $PY gate.py guide_levels /home/user/aac-order/runs/pupil/pupil_64_trial.pt $h $((h + 1)) plain --traffic-margin > logs/gate_guide_levels_$h.log 2>&1; n=$(ls gated/guide_levels/plain/*.json | wc -l); [ $((n % 8)) = 0 ] && echo "guide_levels: $n of 36 hours" >> pipe.log; done; }
mkdir -p gated/guide_levels/plain; for i in 1 2 3 4; do line & sleep 7; done; wait; echo "guide_levels done: $(ls gated/guide_levels/plain/*.json | wc -l) of 36 hours" >> pipe.log
