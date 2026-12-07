#!/bin/bash
# Stage 2's intercept gate: the eight busiest practice hours by the standard of 7 December, trying before it speaks,
# with the 45 degree rule in the safety check (APPROACH_INTERCEPT_MAX_DEG=45), from the frozen worktree
# /home/user/aac-int-fly (the rule checking a clearance against the track too). Beside the rows of runs/pupil/practice_33_network_taught_on_with_hard_hours_trying
# (the same without the rule). bash fly.sh <sessions...>  -> int_session_<n>_practice.csv/.npz
cd /home/user/aac-int-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/int
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER
export APPROACH_INTERCEPT_MAX_DEG=45
for a in "$@"; do
  out=$E/int_session_${a}_practice
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') intercept rule session $a: $(grep TOTAL $out.log | cut -c7-220) | $(.venv/bin/python scripts/intercepts.py $out.npz | sed -n 2p | cut -c1-120)" >> $E/eval.log
done
echo "$(date -u '+%F %T') intercept rule done: $*" >> $E/eval.log
