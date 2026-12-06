#!/bin/bash
# The twelve hard hours with the safeguards' second round (branch wip/stack-seen): the margin with its stack rules
# (--level-margin 300), trying's catch-up (--catch-up 300), a level by a stack judged on what is seen (--stack-seen)
# and an aircraft on the localiser left at its level (--no-final-levels); no option for time:
#   hard_hour_<n>_safeguards_2.csv               first draws   beside ../all/hard_hour_<n>_safeguards.csv and ../hard_hours_12_first_hard_hours_pass_trying.csv
#   hard_hour_<n>_safeguards_2_other_draws.csv   other draws   beside ../all/..._other_draws.csv and ../hard_hours_12_network_kept_trying_other_draws.csv
# Run from the repository's root: bash runs/pupil/stack_seen/fly.sh [hours]. One stream; it carries on where it stopped.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/stack_seen
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN
H="fly --model kept --sessions 24 --first 2 --seed 7201 --busy 13 --hard 26 36 --steady 2 --trying 2 --catch-up 300 --level-margin 300 --stack-seen --no-final-levels --planner runs/pupil/pupil_32_hard_hours.teacher.json --descents by_speed --slowing needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
one() {  # name, hour, more options
  name=$1; a=$2; shift 2
  [ -f $O/$name.csv ] && return
  .venv/bin/python -m approach.ai.pupil $H "$@" --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-260)"
}
say "begin $*"
for spec in "$@"; do  # each: <hour> or <hour>o (other draws)
  a=${spec%o}
  if [ "$spec" = "$a" ]; then one hard_hour_${a}_safeguards_2 $a; else one hard_hour_${a}_safeguards_2_other_draws $a --try 1; fi
done
say "done $*"
