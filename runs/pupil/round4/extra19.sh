#!/bin/bash
# When pipe18's first line is done (hour 20), the second line's hours from the far end (the .busy marks keep the two apart).
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120" ROOT=/home/user/aac-eyes-fly
until [ -f gated/guide_pairs/plain/20.json ]; do sleep 15; done
for h in 188 210 212 159 136 151 8 31 223 201 217 91 67 23 10; do [ -f gated/guide_pairs/plain/$h.json.busy ] || $PY gate.py guide_pairs /home/user/aac-order/runs/pupil/pupil_64_trial.pt $h $((h + 1)) plain --traffic-margin > logs/gate_guide_pairs_$h.log 2>&1; done
n=$(ls gated/guide_pairs/plain/*.json | wc -l); echo "guide_pairs: the far end's line is done, $n of 36 hours" >> pipe.log
