#!/bin/bash
# The 48 practice hours, ordinary traffic, as a no-harm check of the level margin and the departure band:
# arm std from /home/user/aac-hcstd-fly (fa4ec00, the standard on main), arm mb from /home/user/aac-depband-fly
# (ecc0e42) with --level-margin 300 and APPROACH_DEP_BAND=1. bash fly_prac.sh "<arm> <sessions...>" ...
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/prac
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR APPROACH_DEP_BAND
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for job in "$@"; do
  set -- $job; arm=$1; shift
  case $arm in
    std) cd /home/user/aac-hcstd-fly || exit 1; more=""; unset APPROACH_DEP_BAND ;;
    mb) cd /home/user/aac-depband-fly || exit 1; more="--level-margin 300"; export APPROACH_DEP_BAND=1 ;;
    *) continue ;;
  esac
  for a in "$@"; do
    out=$E/${arm}_$a
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly $m --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') $arm $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
f=int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
print(r['arrivals'], r['landed'], f, r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'])" 2>&1)" >> $E/eval.log
  done
done
echo "$(date -u '+%F %T') chain done $*" | cut -c1-80 >> $E/eval.log
