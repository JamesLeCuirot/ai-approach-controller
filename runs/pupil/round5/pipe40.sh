#!/bin/bash
# The guide allowing for the traffic's spread of heights for 60 s and 120 s (APPROACH_GUIDE_SPREAD_S) beside the standard of 23 December, all on aac-spread-fly: network alone on the 80 judging
# hours (r3/spread_base, spread_60, spread_120), then the two live hours in shadow mode, two sets of crews each (r5/live). Skips what is there. Restart: cd r5; setsid nohup bash pipe40.sh &
SC=/tmp/claude-0/s/673045013810/scratchpad; cd $SC/r3; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 W_ROOT=/home/user/aac-spread-fly; G="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1"
one() { mkdir -p $1; W_OUT=$1 W_ENV="$2" /home/user/aac-order/.venv/bin/python where5.py 24 104 > $1/log.txt 2>&1; echo "network alone, $1: $(ls $1/[0-9]*.json | wc -l) hours" >> $SC/r5/pipe.log; }
one spread_base "$G" & one spread_60 "$G APPROACH_GUIDE_SPREAD_S=60" & one spread_120 "$G APPROACH_GUIDE_SPREAD_S=120" & wait; echo "quick hours done" >> $SC/r5/pipe.log
cd /home/user/aac-spread-fly; unset OMP_NUM_THREADS
live() { h=$1; s=$2; o=$SC/r5/live/${h}_$s; [ -f $o.json ] && return; APPROACH_GUIDE_SPREAD_S=120 .venv/bin/python -m approach.live.shadow refly --out $SC/shadow_hours/$h --feed data/raw/live/egkk/$h.jsonl --seed $s --save $o.session.json > $o.log 2>&1; tail -1 $o.log | grep '^{' > $o.json
  echo "live $h crews $s, spread 120: $(python3 -c "
import json; r=json.load(open('$o.json')); print({k: r.get(k) for k in ('landed','separation_losses','losses_with_departures','losses_with_others','go_arounds','gaps_inside_minimum','minutes_per_arrival')})" 2>&1 | tail -1)" >> $SC/r5/pipe.log; }
(live 2026-12-06T1155 1; live 2026-12-06T1555 1) & (live 2026-12-06T1155 2; live 2026-12-06T1555 2) & wait; echo "pipe40 done" >> $SC/r5/pipe.log
