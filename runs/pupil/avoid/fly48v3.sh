#!/bin/bash
# The trial-world network (the standard of 9 December) on the 48 practice hours in the decided setup with the stall
# guard at 5 minutes. From the frozen worktree /home/user/aac-avoid3-fly (adccd8a), with avoiding action. bash fly48.sh <sessions...>
cd /home/user/aac-avoid3-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/avoid/p48v3
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
for a in "$@"; do
  out=$E/practice_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --avoid --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') practice $a: $(grep "^{'session'" $out.log | head -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'stalls_taken_in': [0-9]*\|'avoiding_actions': [0-9]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') done: $1..." >> $E/eval.log
