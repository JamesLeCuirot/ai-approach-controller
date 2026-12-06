#!/bin/bash
# The twelve hard hours with one safeguard alone (branch wip/all): trying counting a catch-up from above as trouble,
# and giving a level to an aircraft told none that a copy shows in a loss (--catch-up 300), with no margin in the
# safety check and no option for time:
#   hard_hour_<n>_catch_up_alone.csv               first draws
#   hard_hour_<n>_catch_up_alone_other_draws.csv   other draws
# Beside the records as it stands and hard_hour_<n>_safeguards[_other_draws].csv (the margin as well).
# Run from the repository's root: bash runs/pupil/all/fly_catch_up_alone.sh <hours> (<n> or <n>o for other draws).
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/all
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT
H="fly --model kept --sessions 24 --first 2 --seed 7201 --busy 13 --hard 26 36 --steady 2 --trying 2 --catch-up 300 --planner runs/pupil/pupil_32_hard_hours.teacher.json --descents by_speed --slowing needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
one() {  # name, hour, more options
  name=$1; a=$2; shift 2
  [ -f $O/$name.csv ] && return
  .venv/bin/python -m approach.ai.pupil $H "$@" --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-260)"
}
say "begin catch-up alone $*"
for spec in "$@"; do
  a=${spec%o}
  if [ "$spec" = "$a" ]; then one hard_hour_${a}_catch_up_alone $a; else one hard_hour_${a}_catch_up_alone_other_draws $a --try 1; fi
done
say "done catch-up alone $*"
