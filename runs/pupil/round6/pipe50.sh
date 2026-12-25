#!/bin/bash
# The standard of 25 December in the wider world (airliners to 45 NM and 17,000 ft), from aac-wide-fly: the check flights (suites.log; rules off must equal the records), then the 36 judging hours with the
# look-ahead (r3/gated/wide) and the four live flights (r6/live). Skips what is there; remove gated/wide/plain/*.busy before a restart. Log r6/pipe.log.
SC=/tmp/claude-0/s/673045013810/scratchpad; cd $SC/r3; PY=/home/user/aac-order/.venv/bin/python; export PYTHONWARNINGS=ignore ROOT=/home/user/aac-wide-fly; G=gated/wide/plain; mkdir -p $G $SC/r6/live
[ -f $SC/widechk/done ] || { bash $SC/wide_checks.sh > $SC/widechk/out.txt 2>&1; touch $SC/widechk/done; echo "check flights flown" >> ../r6/pipe.log; } &
export J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1 J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60"
ALL="11 12 4 8 23 31 67 13 9 16 1 7 6 0 3 5 2 14 15 17 18 20 19 22 21 10 91 217 201 223 151 136 159 212 210 188"
line() { for h in $ALL; do { [ -f $G/$h.json ] || [ -f $G/$h.json.busy ]; } && continue; OMP_NUM_THREADS=1 $PY gate.py wide /home/user/aac-order/runs/pupil/pupil_64_trial.pt $h $((h + 1)) plain --traffic-margin > logs/gate_wide_$h.log 2>&1; n=$(ls $G/*.json | wc -l); [ $((n % 6)) = 0 ] && echo "wide: $n of 36 hours" >> ../r6/pipe.log; done; }
live() { h=$1; s=$2; o=$SC/r6/live/${h}_$s; [ -s $o.json ] && return; (cd $ROOT; .venv/bin/python -m approach.live.shadow refly --out $SC/shadow_hours/$h --feed data/raw/live/egkk/$h.jsonl --seed $s --save $o.session.json > $o.log 2>&1); tail -1 $o.log | grep '^{' > $o.json
  echo "live $h crews $s: $(python3 -c "
import json; r=json.load(open('$o.json')); print({k: r.get(k) for k in ('landed','separation_losses','losses_with_departures','losses_with_others','go_arounds','gaps_inside_minimum','minutes_per_arrival')})" 2>&1 | tail -1)" >> $SC/r6/pipe.log; }
line & sleep 7; line & sleep 7; line & wait
echo "judging hours done: $(ls $G/*.json | wc -l) of 36" >> ../r6/pipe.log
(live 2026-12-06T1155 1; live 2026-12-06T1555 1) & (live 2026-12-06T1155 2; live 2026-12-06T1555 2) & wait; echo "pipe50 done" >> ../r6/pipe.log
