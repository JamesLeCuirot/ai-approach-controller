#!/bin/bash
# The 48 practice sessions in the trial world (crews short of distance come down as their distance asks: --pressed
# needed), flown by the network kept as standard from 7 December (its pair and the look for an emergency, which do
# nothing on an ordinary hour), trying before it speaks, from the frozen worktree /home/user/aac-std-fly. Beside
# runs/pupil/practice_33_network_taught_on_with_hard_hours_trying.csv (the same network, the standard world).
# bash fly.sh <sessions...>   -> trial_session_<n>_practice.csv; carries on where it stopped
cd /home/user/aac-std-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
E=$SC/trial
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER
for a in "$@"; do
  out=$E/trial_session_${a}_practice
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed --pressed needed --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') trial practice session $a: $(grep TOTAL $out.log | cut -c7-220)" >> $E/eval.log
done
echo "$(date -u '+%F %T') trial practice done: $*" >> $E/eval.log
