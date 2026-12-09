#!/bin/bash
# The five surprises, eight busiest practice sessions each, in the setup decided on 8 December (departures, the
# departure controller, the other traffic, the trial world, from handover, trying with the turns away from traffic):
# the network kept and the trial-world network (pupil_64_trial; the same file as ../pupil_64_trial.pt). Emergency,
# rate, closed and storms flown from the frozen worktree /home/user/aac-int-fly (1114599); the change arm from
# /home/user/aac-chg-fly (acbc0ed, with departures turned round at the change: FLY_FROM=/home/user/aac-chg-fly). bash fly.sh <kept|trial> "<arm> <sessions...>" ...   -> <who>_<arm>_<n>.csv
cd "${FLY_FROM:-/home/user/aac-int-fly}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/s46d; F=$SC/teach/fit
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
who=$1; shift
case $who in
  kept) m="--model kept" ;;
  trial) m="--model $F/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes" ;;
  *) exit 1 ;;
esac
for job in "$@"; do
  set -- $job; arm=$1; shift
  case $arm in
    emergency) more="--emergency 20 0.9" ;; rate) more="--rate 10 40 6" ;; closed) more="--closed 20 30" ;;
    storms) more="--storms 2 --crews-avoid" ;; change) more="--change 25" ;; *) continue ;;
  esac
  for a in "$@"; do
    out=$E/${who}_${arm}_$a
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly $m --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') $who $arm $a: $(grep "^{'session'" $out.log | tail -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'losses_with_[a-z]*': [0-9]*\|'storm_entries': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
  done
done
echo "$(date -u '+%F %T') $who done" >> $E/eval.log
