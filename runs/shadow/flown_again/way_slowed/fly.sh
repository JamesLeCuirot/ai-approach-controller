#!/bin/bash
# The recorded live hours flown again with the three options and every safeguard, the way straight in tried slowed
# too (--way-slowed; branch wip/way-in-managed): <hour>.json, beside ../<hour>_three_options_safeguards.json.
# The hours that land on 08R first. Run from the repository's root: bash runs/shadow/flown_again/way_slowed/fly.sh
cd "$(dirname "$0")/../../../.." || exit 1
O=runs/shadow/flown_again/way_slowed
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT
for h in "$@"; do
  [ -f $O/$h.json ] && continue
  .venv/bin/python -m approach.live.shadow refly --out runs/shadow/$h --pupil kept --trying 2 --catch-up 300 --level-margin 300 --way-in --way-slowed --quicker --shorter > $O/$h.log 2>&1
  grep '^{' $O/$h.log | tail -1 > $O/$h.part
  if [ -s $O/$h.part ]; then mv $O/$h.part $O/$h.json; else rm -f $O/$h.part; fi
  echo "$(date -u '+%F %T') $h: $(.venv/bin/python -c "
import json
r = json.load(open('$O/$h.json'))
made = [c for c in r['changes'] if c['kind'] == 'straight in']
print(r['landed'], 'of', r['handed_over'], 'landed,', r['separation_losses'], 'losses,', r['go_arounds'], 'go-arounds,',
      r['gaps_inside_minimum'], 'gaps,', r['minutes_per_arrival'], 'min;', len(r.get('ways_in', [])), 'ways in tried,', len(made), 'made', [(c['aircraft'], c.get('room_made_by')) for c in made])" 2>&1 | tail -1)" >> $O/fly.log
done
echo "$(date -u '+%F %T') done" >> $O/fly.log
