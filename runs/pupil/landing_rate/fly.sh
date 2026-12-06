#!/bin/bash
# Practice sessions (seed 2028) flown by the network kept, trying before it speaks, with a lower landing rate for a
# spell (--rate; branch wip/landing-rate). Nothing has been taught for it: this is how the network of today copes.
#   session_<n>_as_it_stands.csv   no rate: a check against row n of ../practice_33_network_taught_on_with_hard_hours_trying.csv
#   session_<n>_six_10_40.csv      6 NM between every pair on final from minute 10 to minute 40, told ten minutes before
#   session_<n>_departures.csv     5.5 NM for the whole session: the real controllers' middle gap with one departure between
# Run from the repository's root: bash runs/pupil/landing_rate/fly.sh <arm> <sessions...>. One session at a time.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/landing_rate
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT
H="fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
arm=$1; shift
case $arm in
  as_it_stands) more="" ;;
  six_10_40) more="--rate 10 40 6" ;;
  departures) more="--rate 0 120 5.5 --rate-told 0" ;;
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
