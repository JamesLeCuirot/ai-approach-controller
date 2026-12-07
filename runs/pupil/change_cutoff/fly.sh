#!/bin/bash
# The eight busiest practice hours with a change of runway at minute 25 and a cutoff (--change-cutoff), flown by the
# standard of 7 December (the network kept with its pair and the look for an emergency), trying before it speaks,
# from the frozen worktree /home/user/aac-cut-fly. Beside ../whole_arrangement/arr_session_<n>_change.csv (no cutoff).
# bash fly.sh <sessions...>   -> cut_session_<n>_change.csv
cd /home/user/aac-cut-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
E=$SC/chg2
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER
for a in "$@"; do
  out=$E/cut_session_${a}_change
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --change 25 --change-cutoff --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') cutoff change session $a: $(grep TOTAL $out.log | cut -c7-220)" >> $E/eval.log
done
echo "$(date -u '+%F %T') cutoff change done: $*" >> $E/eval.log
