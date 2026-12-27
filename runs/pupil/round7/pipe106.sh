#!/bin/bash
# Landing-rate hour 596 with the limited count flown again with everything kept (a pair landed 2.85 NM inside its spacing, only with the limit). r3/kept/cap_596.jsonl; read: python3 toolate.py cap_596
SC=/tmp/claude-0/s/673045013810/scratchpad; PY=/home/user/aac-order/.venv/bin/python; cd $SC/r3; mkdir -p gated/keep_cap_rate/plain; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 ROOT=/home/user/aac-cap-fly J_TRACE=1 J_KEEP=$SC/r3/kept J_KEEP_NAME=cap_596 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1
export J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60 APPROACH_GUIDE_ROOM_NM=1 APPROACH_GUIDE_STEPS_IN_S=120 APPROACH_GAP_COST=3 APPROACH_GAP_COST_MAX=2"
$PY gate.py keep_cap_rate /home/user/aac-order/runs/pupil/pupil_64_trial.pt 596 597 plain --rates 1 --traffic-margin > logs/gate_keep_cap_rate_596.log 2>&1
echo "hour 596 kept: $($PY -c "
import json; a,b=(json.load(open(f'gated/{n}/plain/596.json')) for n in ('keep_cap_rate','sur98_cap_rate')); K=('landed','worst_gap_short_nm','minutes_per_arrival_all','go_arounds'); print({k:a.get(k) for k in K}, 'same' if all(a.get(k)==b.get(k) for k in K) else 'DIFFERS')" 2>&1 | tail -1); kept file $(ls kept | grep 596 | tr '\n' ' ')" >> ../r6/pipe.log
