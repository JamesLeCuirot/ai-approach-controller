#!/bin/bash
# (Branch wip/next-no-left: STACK_LEFT_S = 0, so an aircraft just out of a hold does NOT still count as at its stack:
# the safeguards' SECOND round in the trial world, files ..._needed_safeguards_2...)
# The twelve hard hours in the trial world (--pressed needed) with the safeguards' third round (branch wip/next): the
# margin with its stack rules (--level-margin 300), trying's catch-up (--catch-up 300), a level by a stack judged on
# what is seen, an aircraft just out of a hold still at its stack (--stack-seen), and an aircraft on the localiser
# left at its level (--no-final-levels); no option for time:
#   hard_hour_<n>_needed_safeguards_2.csv               first draws
#   hard_hour_<n>_needed_safeguards_2_other_draws.csv   other draws
# Beside ../pressed_needed/hard_hour_<n>_as_it_stands[_other_draws].csv on branch wip/descents-needed (the network as
# it stands in that world) and the records with crews as drawn.
# Run from the repository's root: bash runs/pupil/next/fly.sh <hours> (<n> or <n>o for other draws). One stream.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/next_no_left
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN
H="fly --model kept --sessions 24 --first 2 --seed 7201 --busy 13 --hard 26 36 --steady 2 --trying 2 --catch-up 300 --level-margin 300 --stack-seen --no-final-levels --planner runs/pupil/pupil_32_hard_hours.teacher.json --descents by_speed --slowing needed --pressed needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
one() {  # name, hour, more options
  name=$1; a=$2; shift 2
  [ -f $O/$name.csv ] && return
  .venv/bin/python -m approach.ai.pupil $H "$@" --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-260)"
}
say "begin $*"
for spec in "$@"; do
  a=${spec%o}
  if [ "$spec" = "$a" ]; then one hard_hour_${a}_needed_safeguards_2 $a; else one hard_hour_${a}_needed_safeguards_2_other_draws $a --try 1; fi
done
say "done $*"
