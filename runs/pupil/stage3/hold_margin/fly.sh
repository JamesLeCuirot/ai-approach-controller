#!/bin/bash
# Stage 3: the network kept, trying before it speaks, departures, the departure controller and the other traffic, with
# arm "hold" (--hold-weight 0.5) or arm "margin" (--traffic-margin --traffic-turns), from the frozen worktree
# /home/user/aac-floor-fly (e90e622). bash fly.sh <arm> <sessions...> -> <arm>_session_<n>.csv; compare dep4/dep5 kept
# (no option) and turn/ (traffic turns alone).
cd /home/user/aac-floor-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/s3h
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
arm=$1; shift
case $arm in hold) opt="--hold-weight 0.5";; margin) opt="--traffic-margin --traffic-turns";; *) exit 1;; esac
for a in "$@"; do
  out=$E/${arm}_session_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others $opt --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $arm practice $a: $(grep "^{'session'" $out.log | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'departure_wait[a-z_]*': [0-9.]*\|'departure[s]*_held[a-z_]*': [0-9.]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') $arm done: $*" >> $E/eval.log
