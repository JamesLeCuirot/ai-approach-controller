#!/bin/bash
# The thirteen recorded live hours flown again under every safeguard (branch wip/all): the safety check's margin with
# its stack rules (--level-margin 300) and trying counting a catch-up from above as trouble, and giving a level to an
# aircraft told none that a copy shows in a loss (--catch-up 300):
#   <hour>_three_options_safeguards.json   with the three options   beside <hour>_as_it_stands.json and
#   <hour>_safeguards.json                 without them             <hour>_three_options.json (fly.sh)
# The hours flown before trying could give a level to an aircraft told none are in before_the_level_change/.
# Run from the repository's root: bash runs/shadow/flown_again/fly_safeguards.sh. Two hours at a time; it carries on
# where it stopped.   python runs/shadow/flown_again/tally.py as_it_stands safeguards three_options three_options_safeguards
cd "$(dirname "$0")/../../.." || exit 1
O=runs/shadow/flown_again
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT
one() {  # hour, name, more options
  h=$1; how=$2; shift 2
  [ -f $O/${h}_$how.json ] && return
  .venv/bin/python -m approach.live.shadow refly --out runs/shadow/$h --pupil kept --trying 2 --catch-up 300 --level-margin 300 "$@" > $O/${h}_$how.log 2>&1
  grep '^{' $O/${h}_$how.log | tail -1 > $O/${h}_$how.part
  if [ -s $O/${h}_$how.part ]; then mv $O/${h}_$how.part $O/${h}_$how.json; else rm -f $O/${h}_$how.part; fi
  echo "$(date -u '+%F %T') $h $how: $(.venv/bin/python -c "
import json
r = json.load(open('$O/${h}_$how.json'))
print(r['landed'], 'of', r['handed_over'], 'landed,', r['separation_losses'], 'losses,', r['go_arounds'], 'go-arounds,',
      r['gaps_inside_minimum'], 'gaps,', r['minutes_per_arrival'], 'min, margin', r.get('level_margin_ft'))" 2>&1 | tail -1)" >> $O/fly_safeguards.log
}
stream() {
  for h in "$@"; do one $h three_options_safeguards --way-in --quicker --shorter; done
  for h in "$@"; do one $h safeguards; done
}
echo "$(date -u '+%F %T') begin" >> $O/fly_safeguards.log
stream 2026-12-01T0628 2026-12-04T1519 2026-12-05T1004 2026-11-27T1411 2026-11-18T1822 2026-11-25T1708 2026-11-29T1602 &
stream 2026-12-05T1154 2026-11-19T1024 2026-11-30T0629 2026-12-01T1814 2026-11-28T1605 2026-11-29T1839 &
wait
echo "$(date -u '+%F %T') done" >> $O/fly_safeguards.log
