#!/bin/bash
# The twelve hard hours with every safeguard (branch wip/all): the safety check's margin with its stack rules
# (--level-margin 300) and trying counting a catch-up from above as trouble, and giving a level to an aircraft told
# none that a copy shows in a loss (--catch-up 300), the network kept trying before it speaks:
#   hard_hour_<n>_options_safeguards.csv               the three options, first draws   beside ../hard_hours_12_first_hard_hours_pass_trying.csv (1 loss / 3 go-arounds / 10 gaps, 20.25 min)
#   hard_hour_<n>_options_safeguards_other_draws.csv   the three options, other draws   beside ../hard_hours_12_network_kept_trying_other_draws.csv (3 / 1 / 14, 20.04)
#   hard_hour_<n>_safeguards.csv                       no options, first draws
#   hard_hour_<n>_safeguards_other_draws.csv           no options, other draws
# The hours flown before trying could give a level to an aircraft told none are in before_the_level_change/.
# Run from the repository's root: bash runs/pupil/all/fly.sh. Two hours at a time; it carries on where it stopped.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/all
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT
H="fly --model kept --sessions 24 --first 2 --seed 7201 --busy 13 --hard 26 36 --steady 2 --trying 2 --catch-up 300 --level-margin 300 --planner runs/pupil/pupil_32_hard_hours.teacher.json --descents by_speed --slowing needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
one() {  # name, hour, more options
  name=$1; a=$2; shift 2
  [ -f $O/$name.csv ] && return
  .venv/bin/python -m approach.ai.pupil $H "$@" --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-260)"
}
stream() {
  for a in "$@"; do one hard_hour_${a}_options_safeguards $a --way-in --quicker --shorter; done
  for a in "$@"; do one hard_hour_${a}_options_safeguards_other_draws $a --try 1 --way-in --quicker --shorter; done
  for a in "$@"; do one hard_hour_${a}_safeguards $a; done
  for a in "$@"; do one hard_hour_${a}_safeguards_other_draws $a --try 1; done
}
say "begin"
stream 3 4 1 5 10 0 &
stream 2 7 6 8 9 11 &
wait
say "done"
