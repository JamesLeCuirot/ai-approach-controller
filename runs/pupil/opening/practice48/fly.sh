#!/bin/bash
# Stage 3 with the OPENING network (pupil_63_opening), flying every arrival from its handover (--from-handover): the network kept, trying before it
# speaks with the turns away from traffic, departures, the departure controller and the other traffic, on the 48
# practice sessions, from the frozen worktree /home/user/aac-corr-rec (7207d24). Compare turn/s3_session_<n> (the same
# without --from-handover). bash fly.sh <sessions...> -> fh_session_<n>.csv
cd "${WORKTREE:?a worktree of wip/stack-order at 7207d24}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/fho
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
for a in "$@"; do
  out=$E/fho_session_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model runs/pupil/pupil_63_opening.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') opening from handover, practice $a: $(grep "^{'session'" $out.log | head -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'departure_wait_min': [0-9.]*\|'departures_held': [0-9]*\|'departure_held_min': [0-9.]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') done: $*" >> $E/eval.log
