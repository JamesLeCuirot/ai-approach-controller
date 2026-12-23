#!/bin/bash
# After pipe40: the same four live flights with the spread allowed for 60 s (r5/live60).
SC=/tmp/claude-0/s/673045013810/scratchpad; export PYTHONWARNINGS=ignore; while pgrep -f "bash pipe40.sh" > /dev/null; do sleep 10; done; mkdir -p $SC/r5/live60; cd /home/user/aac-spread-fly
live() { h=$1; s=$2; o=$SC/r5/live60/${h}_$s; [ -f $o.json ] && return; APPROACH_GUIDE_SPREAD_S=60 .venv/bin/python -m approach.live.shadow refly --out $SC/shadow_hours/$h --feed data/raw/live/egkk/$h.jsonl --seed $s --save $o.session.json > $o.log 2>&1; tail -1 $o.log | grep '^{' > $o.json
  echo "live $h crews $s, spread 60: $(python3 -c "
import json; r=json.load(open('$o.json')); print({k: r.get(k) for k in ('landed','separation_losses','losses_with_departures','losses_with_others','go_arounds','gaps_inside_minimum','minutes_per_arrival')})" 2>&1 | tail -1)" >> $SC/r5/pipe.log; }
(live 2026-12-06T1155 1; live 2026-12-06T1555 1) & (live 2026-12-06T1155 2; live 2026-12-06T1555 2) & wait; echo "pipe41 done" >> $SC/r5/pipe.log
