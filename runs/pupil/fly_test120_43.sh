#!/bin/bash
# The 120 test sessions (hours kept back for testing, seed 2026), flown once with the trial-world network as the user
# decided on 9 December 2026 (pupil_64_trial, its pair for landing rates and closures, the emergency look), trying with
# the turns away from traffic, from each arrival's handover, in the stage 3 world and the trial world; departures held
# two minutes after a go-around (50171b7). From the frozen worktree /home/user/aac-t43-fly (27d4a42).
cd "${WORKTREE:-/home/user/aac-t43-fly}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/test120_43
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
for a in "$@"; do
  out=$E/test_session_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --test --seed 2026 --sessions 120 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') test $a: $(grep "^{'session'" $out.log | head -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'departure_wait_min': [0-9.]*\|'departures_held': [0-9]*\|'departure_held_min': [0-9.]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') done: $1..." >> $E/eval.log
