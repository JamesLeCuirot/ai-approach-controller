#!/bin/bash
# The twelve hard hours with no arrival told to climb (--no-climbs; branch wip/no-climbs), the network kept trying
# before it speaks, nothing else changed (no safeguard, no option for time):
#   hard_hour_<n>_no_climbs.csv               first draws   beside ../hard_hours_12_first_hard_hours_pass_trying.csv (1 loss / 3 go-arounds / 10 gaps, 20.25 min)
#   hard_hour_<n>_no_climbs_other_draws.csv   other draws   beside ../hard_hours_12_network_kept_trying_other_draws.csv (3 / 1 / 14, 20.04)
# Run from the repository's root: bash runs/pupil/no_climbs/fly.sh <hours> (<n> or <n>o for other draws). One stream.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/no_climbs
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT
H="fly --model kept --sessions 24 --first 2 --seed 7201 --busy 13 --hard 26 36 --steady 2 --trying 2 --no-climbs --planner runs/pupil/pupil_32_hard_hours.teacher.json --descents by_speed --slowing needed"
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
  if [ "$spec" = "$a" ]; then one hard_hour_${a}_no_climbs $a; else one hard_hour_${a}_no_climbs_other_draws $a --try 1; fi
done
say "done $*"
