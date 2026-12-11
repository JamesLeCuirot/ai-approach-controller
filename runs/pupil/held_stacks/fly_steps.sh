#!/bin/bash
# The current standard WITH --stack-steps on the eight busiest practice sessions, ordinary and with each surprise, to count
# the stack exits as the real holds are found (held_stack_exits columns; the flights are otherwise those of
# ../stocktake, ../stall_guard/practice48 and ../change_carry cutdc). From /home/user/aac-steps-fly (a75e950).
# bash fly.sh "<arm> <sessions...>" ...   arms: ordinary emergency rate closed storms change
cd /home/user/aac-steps-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/steps
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for job in "$@"; do
  set -- $job; arm=$1; shift
  case $arm in
    ordinary) more="" ;; emergency) more="--emergency 20 0.9" ;; rate) more="--rate 10 40 6" ;; closed) more="--closed 20 30" ;;
    storms) more="--storms 2 --crews-avoid" ;; change) more="--change 25 --change-cutoff --departures-clear" ;; *) continue ;;
  esac
  for a in "$@"; do
    out=$E/${arm}_$a
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly $m --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --stack-steps $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') $arm $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
print(r['separation_losses'], r['go_arounds'], '| exits', r['stack_exits'], r['stack_exits_out_of_turn'], r['stack_exits_from_above'], '| held', r['held_stack_exits'], r['held_stack_exits_out_of_turn'], r['held_stack_exits_from_above'], '| steps', r['stack_steps'])" 2>&1)" >> $E/eval.log
  done
done
echo "$(date -u '+%F %T') chain done" >> $E/eval.log
