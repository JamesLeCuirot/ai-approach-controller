#!/bin/bash
# Stage 3: the eight busiest practice hours with departures, the departure controller and the other traffic, trying
# before it speaks, flown by the network kept (standard of 7 December) or the departure network (pupil_61), from the
# frozen worktree /home/user/aac-dep4-fly. bash fly.sh <kept|dep> <sessions...>  -> <net>_session_<n>.csv/.npz
cd /home/user/aac-dep4-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/dep4
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
net=$1; shift
if [ $net = dep ]; then m="--model $SC/teach/fit/pupil_61_departures.pt --no-surprise-model"; else m="--model kept"; fi
for a in "$@"; do
  out=$E/${net}_session_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly $m --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $net trying, departures+control+others, $a: $(grep "^{'session'" $out.log | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'departure_wait[a-z_]*': [0-9.]*\|'departure[s]*_held[a-z_]*': [0-9.]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') $net done: $*" >> $E/eval.log
