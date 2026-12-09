#!/bin/bash
# The trial-world network on the eight busiest change hours in the decided setup with --change-holds (the aircraft
# holding at the change keep holding). From /home/user/aac-t43-fly (27d4a42). Compare with s46d's trial_change_<n>.
cd /home/user/aac-t43-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/chg_holds
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
for a in "$@"; do
  out=$E/trial_change_holds_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --change 25 --change-holds --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') change holds $a: $(grep "^{'session'" $out.log | tail -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') done" >> $E/eval.log
