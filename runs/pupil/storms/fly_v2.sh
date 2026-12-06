#!/bin/bash
# Practice sessions (seed 2028) with storm cells drifting across them (--storms N; branch wip/storms), flown by the
# network kept, trying before it speaks. Nothing has been taught for weather: this is how the network of today copes,
# with the safety check keeping back headings into a cell and trying counting an aircraft that goes into one.
#   session_<n>_storms_<N>_v2.csv   as fly.sh, with the second version of the weather check (a route or a hold
#                                   through a cell kept back; an aircraft on such a route tried on a heading)
# Run from the repository's root: bash runs/pupil/storms/fly.sh <N> <sessions...>. One session at a time.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/storms
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN
H="fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
n=$1; shift
say "begin $n cells, second version: $*"
for a in "$@"; do
  name=session_${a}_storms_${n}_v2
  [ -f $O/$name.csv ] && continue
  .venv/bin/python -m approach.ai.pupil $H --storms $n --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-200) | cells and entries: $(tail -1 $O/$name.csv | .venv/bin/python -c "
import csv, sys
r = list(csv.DictReader(open('$O/$name.csv')))[0]
print(r.get('storm_cells'), r.get('storm_entries'))")"
done
say "done $n cells, second version"
