#!/bin/bash
# The same 100 hours with no storms (seed 9604), with the 300 ft level margin and the departure band (APPROACH_DEP_BAND=1), from ecc0e42 (the standard with handover clear, both options off by default).
# on fresh hours never used to choose anything: seeds 9501 closed runway, 9502 landing rate, 9503 emergency, 9504 storms,
# 9505 change of runway (minute 25); days train and train2, 13 arrivals or more, 16 hours each.
# From the frozen copy /home/user/aac-depband-fly. bash fly_stock3.sh "<arm> <sessions...>" ...
cd /home/user/aac-depband-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/mcalm100
export PYTHONWARNINGS=ignore APPROACH_DEP_BAND=1
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for spec in "$@"; do
  set -- $spec; arm=$1; shift
  case $arm in
    closed) more="--seed 9501 --closures 1" ;; rate) more="--seed 9502 --rates 1" ;;
    emergency) more="--seed 9503 --emergencies 1" ;; storms) more="--seed 9604 --storms 2 --crews-avoid" ;; calm) more="--seed 9604" ;; mcalm) more="--seed 9604 --level-margin 300" ;; mband) more="--seed 9604 --storms 2 --crews-avoid --level-margin 300" ;;
    change) more="--seed 9505 --change 25" ;; *) continue ;;
  esac
  for a in "$@"; do
    out=$E/${arm}_$a
    [ -f $out.csv ] && continue
    pgrep -f -- "--out $out\$" > /dev/null && continue
    .venv/bin/python -m approach.ai.pupil fly $m --busy 13 --splits train,train2 --sessions 100 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') $arm $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
f=int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
print(r['arrivals'], r['landed'], f, r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'])" 2>&1)" >> $E/eval.log
  done
done
echo "$(date -u '+%F %T') chain done: $*" >> $E/eval.log
