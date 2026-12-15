#!/bin/bash
# Trying look-soon and the safety options (89b1aa6, off as standard) in the standard of 13 December (hold area 5), on fresh
# hours, against the standard's own flights of them (the hold area's records, runs/pupil/hold_area). From
# /home/user/aac-party-fly. bash fly_party.sh <arm> "<set> <sessions...>" ...
#   arms: all (new party + routes + speeds), party, routes, speeds
#   sets: c9401 c9411 c9421 x9305 x9306 m9301 o9304
cd /home/user/aac-flow2-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/party; R=/home/user/aac-order/runs/pupil/hold_area
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_NO_DEEPER APPROACH_TRY_RESEED APPROACH_FLOW_CAP
arm=$1; shift; extra=""
case $arm in
  all) export APPROACH_NEW_PARTY=1 APPROACH_CHECK_ROUTES=1 APPROACH_SPEED_CHECK=1 ;;
  party) export APPROACH_NEW_PARTY=1 ;;
  routes) export APPROACH_CHECK_ROUTES=1 ;;
  speeds) export APPROACH_SPEED_CHECK=1 ;;
  deeper) export APPROACH_NO_DEEPER=1 ;;
  soon) extra="--look-soon" ;;
  reseed) export APPROACH_TRY_RESEED=1 ;;
  flow8) export APPROACH_FLOW_CAP=8 ;;
  flow8r) export APPROACH_FLOW_CAP=8 APPROACH_TRY_RESEED=1 ;;
  all4) export APPROACH_NEW_PARTY=1 APPROACH_CHECK_ROUTES=1 APPROACH_SPEED_CHECK=1 APPROACH_NO_DEEPER=1 ;;
  *) exit 1 ;;
esac
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for spec in "$@"; do
  set -- $spec; set_=$1; shift
  case $set_ in
    c9401) more="--seed 9401 --sessions 16 --closures 1"; base=$R/round1/closed ;;
    c9411) more="--seed 9411 --sessions 16 --closures 1"; base=$R/round2/closed_area5 ;;
    c9421) more="--seed 9421 --sessions 16 --closures 1"; base=$R/round3/closed_area5 ;;
    x9305) more="--seed 9305 --sessions 32 --change 25"; base=$R/round1/change ;;
    x9306) more="--seed 9306 --sessions 32 --change 25"; base=$R/round3/change_area5 ;;
    m9301) more="--seed 9301 --sessions 32 --emergencies 0.3 --rates 0.3 --closures 0.3"; base=$R/round2/mixed_area5 ;;
    o9304) more="--seed 9304 --sessions 16"; base=$R/round2/ordinary_area5 ;;
    *) continue ;;
  esac
  for a in "$@"; do
    out=$E/${arm}_${set_}_$a
    [ -f $out.csv ] && continue
    pgrep -f -- "--out $out\$" > /dev/null && continue
    .venv/bin/python -m approach.ai.pupil fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $extra $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') $arm $set_ $a: $(python3 -c "
import csv; f=lambda r: int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
g=lambda p: (lambda r: ' '.join(str(x) for x in (r['landed'], f(r), r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'])))(list(csv.DictReader(open(p)))[0])
print(g('$out.csv'), '| standard:', g('${base}_$a.csv'))" 2>&1)" >> $E/eval.log
  done
done
echo "$(date -u '+%F %T') chain done: $arm $*" >> $E/eval.log
