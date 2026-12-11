#!/bin/bash
# The standard (with the built stack rule) on the closed-runway and landing-rate hours, every position kept, to trace
# the stack exits still out of turn. From /home/user/aac-built-fly (b1c76fa). bash trace_built.sh "<arm> <sessions...>" ...
cd /home/user/aac-built-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/btrace
export PYTHONWARNINGS=ignore PYTHONPATH=.
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for job in "$@"; do
  set -- $job; arm=$1; shift
  case $arm in rate) more="--rate 10 40 6" ;; closed) more="--closed 20 30" ;; *) continue ;; esac
  for a in "$@"; do
    out=$E/${arm}_$a
    [ -f $out.csv ] && continue
    KEEP=$out .venv/bin/python scripts/keep_flight_deps.py fly $m --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --stack-rule built $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') $arm $a done" >> $E/eval.log
  done
done
echo "$(date -u '+%F %T') chain done" >> $E/eval.log
