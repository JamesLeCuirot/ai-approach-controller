#!/bin/bash
# The stack-order rules of 7 December in the safety check (APPROACH_STACK_ORDER: "bottom", no aircraft taken out of
# its hold while another holds more than 300 ft below it; "built", as bottom and no aircraft of a stack given a level
# at or below one ahead of it there), in the current standard on the eight busiest practice sessions with stacks
# (ordinary, a lower landing rate, a closed runway, a change of runway with the cutoff and the climb-out check),
# counted with the held columns. Against ../held_stacks (the same without a rule). From /home/user/aac-held-fly
# (a90c0ec). bash fly_order.sh <rule> "<arm> <sessions...>" ...
cd /home/user/aac-held-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/order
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
