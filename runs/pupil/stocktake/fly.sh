#!/bin/bash
# Stocktake of the surprises in the standard of 10 December (the trial-world network trying, with the pair outside
# changes and emergencies; the decided world; the stall guard at 5 minutes), eight busiest practice sessions each,
# against ../stages456_decided/trial_* (flown before the stall guard and the departures' hold after a go-around).
# From /home/user/aac-dc-fly (68a8c9c). bash fly.sh "<arm> <sessions...>" ...   -> <arm>_<n>.csv
cd /home/user/aac-dc-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/stock
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for job in "$@"; do
  set -- $job; arm=$1; shift
  case $arm in
    emergency) more="--emergency 20 0.9" ;; rate) more="--rate 10 40 6" ;; closed) more="--closed 20 30" ;;
    storms) more="--storms 2 --crews-avoid" ;; *) continue ;;
  esac
  for a in "$@"; do
    out=$E/${arm}_$a
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly $m --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') $arm $a: $(grep "^{'session'" $out.log | tail -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'losses_with_[a-z]*': [0-9]*\|'storm_entries': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
  done
done
echo "$(date -u '+%F %T') chain done" >> $E/eval.log
