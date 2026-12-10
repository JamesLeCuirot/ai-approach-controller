#!/bin/bash
# Hard hours (seed 7201 --first 2 --busy 13 --hard 26 36) in the decided setup, the trial-world network trying with
# four sets of crews (--draws 4), the stall guard on (standard). From /home/user/aac-draws-fly (58a350f).
# Compare with ../avoid/hard/base_hard_* (two sets, the stall guard at 5). bash fly_hard.sh <n...>
cd /home/user/aac-draws-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/draws/hard
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
for a in "$@"; do
  out=$E/draws4_hard_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --sessions 24 --first 2 --seed 7201 --busy 13 --hard 26 36 --trying 2 --draws 4 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') draws4 hard $a: $(grep "^{'session'" $out.log | head -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'stalls_taken_in': [0-9]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') draws4 done: $1..." >> $E/eval.log
