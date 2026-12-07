#!/bin/bash
# Stage 3 on the practice sessions: the network kept, trying before it speaks, with departures, the departure
# controller and the other traffic, from the frozen worktree /home/user/aac-s3-fly (8696dcd: Gatwick's own arrivals left out of the other traffic) (the eight busiest are in
# $SC/dep4/kept_session_<n>). bash fly.sh <sessions...>  -> s3_session_<n>.csv (the departure network, pupil_61_departures)
cd /home/user/aac-s3-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/s3d
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
for a in "$@"; do
  out=$E/s3_session_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model $SC/teach/fit/pupil_61_departures.pt --no-surprise-model --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') practice $a: $(grep "^{'session'" $out.log | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'departure_wait[a-z_]*': [0-9.]*\|'departure[s]*_held[a-z_]*': [0-9.]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') done: $*" >> $E/eval.log
