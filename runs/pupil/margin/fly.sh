#!/bin/bash
# The safety check's margin between two aircraft changing height together (APPROACH_LEVEL_MARGIN_FT=300, branch
# wip/safety-margin) on the twelve hard hours, with the network kept trying before it speaks, as it stands otherwise:
#   hard_hour_<n>_margin_300.csv              beside ../hard_hours_12_first_hard_hours_pass_trying.csv      (1 loss / 3 go-arounds / 10 gaps, 20.25 min)
#   hard_hour_<n>_margin_300_other_draws.csv  beside ../hard_hours_12_network_kept_trying_other_draws.csv   (3 / 1 / 14, 20.04)
# and first, one hour with no margin, to see that this machine flies an hour exactly as the record has it:
#   hard_hour_8_no_margin_check.csv           beside session 10 of the first file
# Run from the repository's root: bash runs/pupil/margin/fly.sh. Three hours at a time; it carries on where it stopped.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/margin
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES
H="fly --model kept --sessions 24 --first 2 --seed 7201 --busy 13 --hard 26 36 --steady 2 --trying 2 --planner runs/pupil/pupil_32_hard_hours.teacher.json --descents by_speed --slowing needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
one() {  # margin (ft), name, hour, more options
  m=$1; name=$2; a=$3; shift 3
  [ -f $O/$name.csv ] && return
  APPROACH_LEVEL_MARGIN_FT=$m .venv/bin/python -m approach.ai.pupil $H "$@" --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-260)"
}
stream() {
  for a in $(seq $1 3 11); do one 300 hard_hour_${a}_margin_300 $a; done
  for a in $(seq $1 3 11); do one 300 hard_hour_${a}_margin_300_other_draws $a --try 1; done
}
say "begin"
one 0 hard_hour_8_no_margin_check 8 &
stream 0 & stream 1 & stream 2 &
wait
say "done"
