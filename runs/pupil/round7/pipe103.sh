#!/bin/bash
# The live flights that went wrong with the new standard, flown again from aac-says-fly (0a5c6f8 and the guide's record; nothing asked for) with what the guide changed kept: 1555 crews 2, 1155 crews 1.
# r6/live_new/says_*: must be the same flights as prop_*. Restart: cd r6; setsid nohup nice -n 5 bash pipe103.sh > pipe103.out 2>&1 &
SC=/tmp/claude-0/s/673045013810/scratchpad; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1; cd /home/user/aac-says-fly
for j in 2026-12-06T1555:2 2026-12-06T1155:1; do h=${j%:*}; s=${j#*:}; o=$SC/r6/live_new/says_${h}_$s; [ -s $o.json ] && continue
  .venv/bin/python -m approach.live.shadow refly --out $SC/shadow_hours/$h --feed data/raw/live/egkk/$h.jsonl --seed $s --save $o.session.json > $o.log 2>&1; tail -1 $o.log | grep '^{' > $o.json
  echo "guide's record $h crews $s: $(python3 -c "
import json; a,b=(json.load(open('$SC/r6/live_new/%s_${h}_$s.json' % v)) for v in ('says','prop')); K=('landed','separation_losses','losses_with_departures','losses_with_others','close_traffic_133','go_arounds','minutes_per_arrival','instructions','aircraft')
print('same flight as the version proposed' if all(a.get(k)==b.get(k) for k in K) else ('DIFFERS',[(k,a.get(k),b.get(k)) for k in K if k!='aircraft' and a.get(k)!=b.get(k)]), '| guided', a['guided'], 'stepped in', a['stepped_in'])" 2>&1 | tail -1)" >> $SC/r6/pipe.log; done; echo "guide's record done" >> $SC/r6/pipe.log
