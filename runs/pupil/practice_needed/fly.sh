#!/bin/bash
# The 48 practice sessions (seed 2028, 753 arrivals; never learnt from) flown by the network kept, trying before it
# speaks, in a world where crews short of distance come down as their distance asks (--pressed needed; branch
# wip/descents-needed):
#   session_<n>_as_it_stands.csv   no option, no safeguard        beside row n of ../practice_33_network_taught_on_with_hard_hours_trying.csv
#   session_<n>_package.csv        the three options and every safeguard   (crews as drawn, as it stands: 753 landed, 0 losses, 7 go-arounds, 3 gaps)
#   session_<n>_way_slowed.csv     the same with the way straight in tried slowed too (--way-slowed)
# and of ../practice_48_real_controllers.csv (the real controllers on the same sessions).
# Run from the repository's root: bash runs/pupil/practice_needed/fly.sh <arm> <sessions...>. One session at a time;
# it carries on where it stopped.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/practice_needed
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN
H="fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed --pressed needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
arm=$1; shift
case $arm in
  as_it_stands) more="" ;;
  package) more="--catch-up 300 --level-margin 300 --way-in --quicker --shorter" ;;
  way_slowed) more="--catch-up 300 --level-margin 300 --way-in --quicker --shorter --way-slowed" ;;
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
