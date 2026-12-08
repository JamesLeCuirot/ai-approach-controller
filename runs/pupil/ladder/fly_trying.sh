#!/bin/bash
# Stage 4: the ladder network (runs/pupil/pupil_60_ladder.pt) and the network kept, trying before they speak, on
# the eight busiest practice sessions, ordinary hours, the stack order counted; from the frozen worktree
# a worktree of wip/stack-order at 20698c3. bash fly.sh <kept|ladder> <sessions...> -> <arm>_session_<n>.csv
cd /home/user/aac-floor-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/ladtry
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
arm=$1; shift
case $arm in kept) m="--model kept";; ladder) m="--model runs/pupil/pupil_60_ladder.pt --no-surprise-model";; *) exit 1;; esac
for a in "$@"; do
  out=$E/${arm}_session_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly $m --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $arm practice $a: $(grep "^{'session'" $out.log | head -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'stack_exits': [0-9]*\|'stack_exits_out_of_turn': [0-9]*\|'stack_exits_from_above': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') $arm done: $*" >> $E/eval.log
