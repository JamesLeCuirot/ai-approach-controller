#!/bin/bash
# The twelve hard hours with no arrival told to climb AND every safeguard of the first round (branch wip/no-climbs):
# --no-climbs with the safety check's margin and its stack rules (--level-margin 300) and trying's catch-up
# (--catch-up 300); the network kept trying before it speaks, no option for time:
#   hard_hour_<n>_no_climbs_safeguards.csv               first draws
#   hard_hour_<n>_no_climbs_safeguards_other_draws.csv   other draws
# Beside the records as it stands, hard_hour_<n>_no_climbs[_other_draws].csv here (no climbs alone: six hours, then
# stopped) and runs/pupil/all/hard_hour_<n>_safeguards[_other_draws].csv on wip/all (the safeguards alone).
# Why together: sorted by kind, the losses of separation left under the safeguards are climbs and stack levels; the
# catch-ups from above are gone. No climbs alone takes away a climb that undoes a level given twice.
# Run from the repository's root: bash runs/pupil/no_climbs/fly_with_safeguards.sh <hours> (<n> or <n>o). One stream.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/no_climbs
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT
H="fly --model kept --sessions 24 --first 2 --seed 7201 --busy 13 --hard 26 36 --steady 2 --trying 2 --no-climbs --catch-up 300 --level-margin 300 --planner runs/pupil/pupil_32_hard_hours.teacher.json --descents by_speed --slowing needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
one() {  # name, hour, more options
  name=$1; a=$2; shift 2
  [ -f $O/$name.csv ] && return
  .venv/bin/python -m approach.ai.pupil $H "$@" --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-260)"
}
say "begin with the safeguards $*"
for spec in "$@"; do
  a=${spec%o}
  if [ "$spec" = "$a" ]; then one hard_hour_${a}_no_climbs_safeguards $a; else one hard_hour_${a}_no_climbs_safeguards_other_draws $a --try 1; fi
done
say "done with the safeguards $*"
