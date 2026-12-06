#!/bin/bash
# The twelve hard hours in a world where crews short of distance come down as their distance asks (--pressed needed;
# branch wip/descents-needed), the network kept trying before it speaks as it stands (no option, no safeguard):
#   hard_hour_<n>_as_it_stands.csv               first draws   beside ../hard_hours_12_first_hard_hours_pass_trying.csv (crews as drawn: 1 loss / 3 go-arounds / 10 gaps, 20.25 min)
#   hard_hour_<n>_as_it_stands_other_draws.csv   other draws   beside ../hard_hours_12_network_kept_trying_other_draws.csv (3 / 1 / 14, 20.04)
# Run from the repository's root: bash runs/pupil/pressed_needed/fly.sh. Two hours at a time; it carries on where it stopped.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/pressed_needed
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT
H="fly --model kept --sessions 24 --first 2 --seed 7201 --busy 13 --hard 26 36 --steady 2 --trying 2 --planner runs/pupil/pupil_32_hard_hours.teacher.json --descents by_speed --slowing needed --pressed needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
one() {  # name, hour, more options
  name=$1; a=$2; shift 2
  [ -f $O/$name.csv ] && return
  .venv/bin/python -m approach.ai.pupil $H "$@" --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-260)"
}
stream() {
  for a in "$@"; do one hard_hour_${a}_as_it_stands $a; done
  for a in "$@"; do one hard_hour_${a}_as_it_stands_other_draws $a --try 1; done
}
say "begin"
stream 3 4 1 5 10 0 &
stream 2 7 6 8 9 11 &
wait
say "done"
