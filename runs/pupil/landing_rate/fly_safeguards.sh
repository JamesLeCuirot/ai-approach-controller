#!/bin/bash
# As fly.sh's six_10_40 (6 NM between every pair on final from minute 10 to minute 40), with the first round's
# safeguards on (--level-margin 300 --catch-up 300): does what the safeguards do at the stacks pay where a lower
# landing rate makes real traffic hold?
#   session_<n>_six_10_40_safeguards.csv   beside session_<n>_six_10_40.csv
# Run from the repository's root: bash runs/pupil/landing_rate/fly_safeguards.sh <sessions...>. One at a time.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/landing_rate
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT
H="fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed --rate 10 40 6 --catch-up 300 --level-margin 300"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
say "begin six_10_40_safeguards $*"
for a in "$@"; do
  name=session_${a}_six_10_40_safeguards
  [ -f $O/$name.csv ] && continue
  .venv/bin/python -m approach.ai.pupil $H --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-260)"
done
say "done six_10_40_safeguards"
