#!/bin/bash
# The live hours with an arrival judged twice kept an arrival (aac-twice-fly): the guide's spread off and 60 s, two sets of crews each (r5/fixed_0, r5/fixed_60). Skips what is there.
SC=/tmp/claude-0/s/673045013810/scratchpad; export PYTHONWARNINGS=ignore; cd /home/user/aac-twice-fly; mkdir -p $SC/r5/fixed_0 $SC/r5/fixed_60
live() { w=$1; h=$2; s=$3; o=$SC/r5/fixed_$w/${h}_$s; [ -s $o.json ] && return; APPROACH_GUIDE_SPREAD_S=$w .venv/bin/python -m approach.live.shadow refly --out $SC/shadow_hours/$h --feed data/raw/live/egkk/$h.jsonl --seed $s --save $o.session.json > $o.log 2>&1; tail -1 $o.log | grep '^{' > $o.json
  echo "fixed: live $h crews $s, spread $w: $(python3 -c "
import json; r=json.load(open('$o.json')); print({k: r.get(k) for k in ('landed','separation_losses','losses_with_departures','losses_with_others','go_arounds','gaps_inside_minimum','minutes_per_arrival')})" 2>&1 | tail -1)" >> $SC/r5/pipe.log; }
A=2026-12-06T1155; B=2026-12-06T1555
(live 0 $A 1; live 0 $B 1; live 60 $A 1; live 60 $B 1) & (live 0 $A 2; live 0 $B 2; live 60 $A 2; live 60 $B 2) & wait; echo "pipe42 done" >> $SC/r5/pipe.log
