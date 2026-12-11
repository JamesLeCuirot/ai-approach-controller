#!/bin/bash
# The "ahead" stack rule (APPROACH_STACK_ORDER=ahead: as built, and among aircraft still on their way to a stack none
# is given a level at or below one more than 2 NM nearer the fix) in the standard of 11 December on the eight busiest
# practice sessions of each kind with stacks, counted with the held columns. Against ../held_stacks/order (built, the
# standard). From /home/user/aac-ahead-fly. bash fly.sh <rule> "<arm> <sessions...>" ...
cd /home/user/aac-ahead-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/ahead
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_INTERCEPT_MAX_DEG
rule=$1; shift
export APPROACH_STACK_ORDER=$rule
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for job in "$@"; do
  set -- $job; arm=$1; shift
  case $arm in
    ordinary) more="" ;; emergency) more="--emergency 20 0.9" ;; rate) more="--rate 10 40 6" ;; closed) more="--closed 20 30" ;;
    storms) more="--storms 2 --crews-avoid" ;;
    change) more="--change 25 --change-cutoff --departures-clear" ;; *) continue ;;
  esac
  for a in "$@"; do
    out=$E/${rule}_${arm}_$a
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly $m --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') $rule $arm $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
print(r['separation_losses'], r['go_arounds'], '| exits', r['stack_exits'], r['stack_exits_out_of_turn'], r['stack_exits_from_above'], '| held', r['held_stack_exits'], r['held_stack_exits_out_of_turn'], r['held_stack_exits_from_above'])" 2>&1)" >> $E/eval.log
  done
done
echo "$(date -u '+%F %T') chain done" >> $E/eval.log
