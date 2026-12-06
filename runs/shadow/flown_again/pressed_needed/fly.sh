#!/bin/bash
# The recorded live hours flown again in a world where crews short of distance come down as their distance asks
# (--pressed needed; branch wip/descents-needed), with the three options and every safeguard:
#   <hour>_package.json       as the package stands
#   <hour>_way_slowed.json    with the way straight in tried slowed too, and room made (--way-slowed)
#   <hour>_as_it_stands.json  the network as it stands in that world: no option, no safeguard
# Beside ../<hour>_three_options_safeguards.json on branch wip/all (the same package, crews as drawn).
# Run from the repository's root: bash runs/shadow/flown_again/pressed_needed/fly.sh <hours>. One at a time.
cd "$(dirname "$0")/../../../.." || exit 1
O=runs/shadow/flown_again/pressed_needed
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT
one() {  # hour, name, more options
  h=$1; how=$2; shift 2
  [ -f $O/${h}_$how.json ] && return
  .venv/bin/python -m approach.live.shadow refly --out runs/shadow/$h --pupil kept --trying 2 --catch-up 300 --level-margin 300 --way-in --quicker --shorter --pressed needed "$@" > $O/${h}_$how.log 2>&1
  grep '^{' $O/${h}_$how.log | tail -1 > $O/${h}_$how.part
  if [ -s $O/${h}_$how.part ]; then mv $O/${h}_$how.part $O/${h}_$how.json; else rm -f $O/${h}_$how.part; fi
  echo "$(date -u '+%F %T') $h $how: $(.venv/bin/python -c "
import json
r = json.load(open('$O/${h}_$how.json'))
made = [c for c in r['changes'] if c['kind'] == 'straight in']
print(r['landed'], 'of', r['handed_over'], 'landed,', r['separation_losses'], 'losses,', r['go_arounds'], 'go-arounds,',
      r['gaps_inside_minimum'], 'gaps,', r['minutes_per_arrival'], 'min;', len(r.get('ways_in', [])), 'ways in tried,', len(made), 'made', [(c['aircraft'], c.get('slowed', False), c.get('room_made_by')) for c in made], r['simulated_crews'])" 2>&1 | tail -1)" >> $O/fly.log
}
bare() {  # hour: the network as it stands (no option, no safeguard), in that world
  h=$1; how=as_it_stands
  [ -f $O/${h}_$how.json ] && return
  .venv/bin/python -m approach.live.shadow refly --out runs/shadow/$h --pupil kept --trying 2 --pressed needed > $O/${h}_$how.log 2>&1
  grep '^{' $O/${h}_$how.log | tail -1 > $O/${h}_$how.part
  if [ -s $O/${h}_$how.part ]; then mv $O/${h}_$how.part $O/${h}_$how.json; else rm -f $O/${h}_$how.part; fi
  echo "$(date -u '+%F %T') $h $how: $(.venv/bin/python -c "
import json
r = json.load(open('$O/${h}_$how.json'))
print(r['landed'], 'of', r['handed_over'], 'landed,', r['separation_losses'], 'losses,', r['go_arounds'], 'go-arounds,',
      r['gaps_inside_minimum'], 'gaps,', r['minutes_per_arrival'], 'min', r['simulated_crews'])" 2>&1 | tail -1)" >> $O/fly.log
}
for h in "$@"; do one $h package; one $h way_slowed --way-slowed; done
for h in "$@"; do bare $h; done
echo "$(date -u '+%F %T') done" >> $O/fly.log
