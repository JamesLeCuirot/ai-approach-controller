#!/bin/bash
# The thirteen recorded live hours flown again by the network kept, trying before it speaks, from the handovers each
# hour's folder holds (its judged file, or rebuilt from the session it flew: approach.live.shadow.handovers), crews 1:
#   <hour>_as_it_stands.json    no options
#   <hour>_three_options.json   the look for a way straight in, the look for time and the look for a shorter final
# Run from the repository's root: bash runs/shadow/flown_again/fly.sh. Two hours at a time; it carries on where it
# stopped. tally.py beside this file sets them beside the real controllers (each hour's compare.json).
cd "$(dirname "$0")/../../.." || exit 1
O=runs/shadow/flown_again
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT
one() {  # hour, name, options
  h=$1; how=$2; shift 2
  [ -f $O/${h}_$how.json ] && return
  .venv/bin/python -m approach.live.shadow refly --out runs/shadow/$h --pupil kept --trying 2 "$@" > $O/${h}_$how.log 2>&1
  grep '^{' $O/${h}_$how.log | tail -1 > $O/${h}_$how.part
  if [ -s $O/${h}_$how.part ]; then mv $O/${h}_$how.part $O/${h}_$how.json; else rm -f $O/${h}_$how.part; fi
  echo "$(date -u '+%F %T') $h $how: $(.venv/bin/python -c "
import json
r = json.load(open('$O/${h}_$how.json'))
print(r['landed'], 'of', r['handed_over'], 'landed,', r['separation_losses'], 'losses,', r['go_arounds'], 'go-arounds,',
      r['gaps_inside_minimum'], 'gaps,', r['minutes_per_arrival'], 'min')" 2>&1 | tail -1)" >> $O/fly.log
}
stream() {
  for h in "$@"; do
    one $h as_it_stands
    one $h three_options --way-in --quicker --shorter
  done
}
echo "$(date -u '+%F %T') begin" >> $O/fly.log
stream 2026-12-04T1519 2026-12-05T1004 2026-11-27T1411 2026-11-18T1822 2026-11-25T1708 2026-11-29T1602 2026-12-01T0628 &
stream 2026-12-05T1154 2026-11-19T1024 2026-11-30T0629 2026-12-01T1814 2026-11-28T1605 2026-11-29T1839 &
wait
echo "$(date -u '+%F %T') done" >> $O/fly.log
