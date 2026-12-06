#!/bin/bash
# Practice sessions (seed 2028) with the runway closed for ten minutes, from minute 20 to minute 30, told five
# minutes before (--closed 20 30; branch wip/together-next), flown by the network kept, trying before it speaks.
# Nothing acts on the closure yet: this is how the network of today copes (an aircraft that reaches two miles from
# a closed runway goes around).
#   session_<n>_closed_20_30.csv   the last columns: the minutes closed, and the go-arounds it caused
# Run from the repository's root: bash runs/pupil/closed/fly.sh <sessions...>. One session at a time.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/closed
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN
H="fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed --closed 20 30"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
say "begin closed 20 to 30: $*"
for a in "$@"; do
  name=session_${a}_closed_20_30
  [ -f $O/$name.csv ] && continue
  .venv/bin/python -m approach.ai.pupil $H --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-200) | go-arounds at the closed runway: $(.venv/bin/python -c "
import csv
r = list(csv.DictReader(open('$O/$name.csv')))[0]
print(r.get('closed_go_arounds'))")"
done
say "done closed 20 to 30"
