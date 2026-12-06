#!/bin/bash
# The 48 practice sessions (seed 2028, 753 arrivals; never learnt from) flown by the network kept, trying before it
# speaks, under every safeguard (branch wip/all): the safety check's margin with its stack rules (--level-margin 300)
# and trying counting a catch-up from above as trouble (--catch-up 300):
#   session_<n>_safeguards.csv           without the options   beside row n of ../practice_33_network_taught_on_with_hard_hours_trying.csv
#   session_<n>_options_safeguards.csv   with the three options (--way-in --quicker --shorter)   (as it stands: 753 landed, 0 losses, 7 go-arounds, 3 gaps)
# and of ../practice_48_real_controllers.csv (the real controllers on the same sessions).
# Run from the repository's root: bash runs/pupil/practice_safeguards/fly.sh <arm> <sessions...>. One session at a
# time; it carries on where it stopped. An arm: as_it_stands (a check against the record), safeguards, options_safeguards.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/practice_safeguards
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT
H="fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
arm=$1; shift
case $arm in
  as_it_stands) more="" ;;
  safeguards) more="--catch-up 300 --level-margin 300" ;;
  options_safeguards) more="--catch-up 300 --level-margin 300 --way-in --quicker --shorter" ;;
  *) echo "which arm?"; exit 1 ;;
esac
say "begin $arm $*"
for a in "$@"; do
  name=session_${a}_$arm
  [ -f $O/$name.csv ] && continue
  .venv/bin/python -m approach.ai.pupil $H $more --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-260)"
done
say "done $arm"
