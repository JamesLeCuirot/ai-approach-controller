#!/bin/bash
# Stage 3: the eight busiest practice hours with Gatwick's real departures (fly --departures), flown by the standard
# of 7 December (the network kept with its pair and the look for an emergency), trying before it speaks, the safety
# check and trying aware of departures (c938f82), from the frozen worktree /home/user/aac-dep-fly.
# Beside ../whole_arrangement (practice rows of practice_33: no departures) and $SC/dep/alone_kept_<n> (alone, 3d5397f).
# bash fly.sh <sessions...>   -> dep_session_<n>_practice.csv
cd /home/user/aac-dep-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
E=$SC/dep3
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER
for a in "$@"; do
  out=$E/dep_session_${a}_practice
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') departures session $a: $(grep TOTAL $out.log | cut -c7-220) | $(grep -o "'departures_gone': [0-9]*\|'departure_wait_min': [0-9.]*\|'departure_wait_max_min': [0-9.]*\|'losses_with_departures': [0-9]*" $out.log | head -4 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') departures done: $*" >> $E/eval.log
