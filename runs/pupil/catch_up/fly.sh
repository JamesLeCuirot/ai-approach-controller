#!/bin/bash
# The twelve hard hours with both safeguards: the safety check's margin (APPROACH_LEVEL_MARGIN_FT=300) and trying
# counting a catch-up from above as trouble (--catch-up 300), the network kept trying before it speaks, as it stands
# otherwise (branch wip/catch-up):
#   hard_hour_<n>_margin_300_catch_up_300.csv              beside ../hard_hours_12_first_hard_hours_pass_trying.csv    (1 loss / 3 go-arounds / 10 gaps, 20.25 min)
#   hard_hour_<n>_margin_300_catch_up_300_other_draws.csv  beside ../hard_hours_12_network_kept_trying_other_draws.csv (3 / 1 / 14, 20.04)
# and beside the margin alone (branch wip/safety-margin, runs/pupil/margin).
# Run from the repository's root: bash runs/pupil/catch_up/fly.sh. Two hours at a time; it carries on where it stopped.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/catch_up
export PYTHONWARNINGS=ignore APPROACH_LEVEL_MARGIN_FT=300
unset APPROACH_EXPEDITES
H="fly --model kept --sessions 24 --first 2 --seed 7201 --busy 13 --hard 26 36 --steady 2 --trying 2 --catch-up 300 --planner runs/pupil/pupil_32_hard_hours.teacher.json --descents by_speed --slowing needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
one() {  # name, hour, more options
  name=$1; a=$2; shift 2
  [ -f $O/$name.csv ] && return
  .venv/bin/python -m approach.ai.pupil $H "$@" --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-260)"
}
stream() {
  for a in "$@"; do one hard_hour_${a}_margin_300_catch_up_300 $a; done
  for a in "$@"; do one hard_hour_${a}_margin_300_catch_up_300_other_draws $a --try 1; done
}
say "begin"
stream 4 1 0 2 8 10 &
stream 3 5 7 6 9 11 &
wait
say "done"
