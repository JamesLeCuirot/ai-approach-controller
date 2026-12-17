#!/bin/bash
# One level to one aircraft in a stack (APPROACH_STACK_LEVELS=free) and flow control (APPROACH_FLOW_CAP=8), alone and
# together, in today's standard (b858f60: built, hold area 5, no-closer), on the 16 fresh closed hours (seed 9401), on
# the standard's own draws and on the first reseed's, against the standard's flights of them (noise_and_options/flown:
# deeper = today's standard, deeperr = it reseeded). From the frozen copy /home/user/aac-chold-fly.
# the closure hold (APPROACH_CLOSURE_HOLD). SET=<c9401|x9305|m9301|o9304> bash fly_levels6.sh <arm> <sessions...>
cd /home/user/aac-chold-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/levels; R=/home/user/aac-order/runs/pupil/noise_and_options/flown
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_NO_DEEPER APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD
arm=$1; shift; SET=${SET:-c9401}
case $SET in
  c9401) more="--seed 9401 --sessions 16 --closures 1" ;;
  x9305) more="--seed 9305 --sessions 32 --change 25" ;;
  m9301) more="--seed 9301 --sessions 32 --emergencies 0.3 --rates 0.3 --closures 0.3" ;;
  o9304) more="--seed 9304 --sessions 16" ;;
  *) exit 1 ;;
esac
case $arm in
  chold) export APPROACH_CLOSURE_HOLD=0; base=deeper ;;
  choldr) export APPROACH_CLOSURE_HOLD=0 APPROACH_TRY_RESEED=1; base=deeperr ;;
  chold5) export APPROACH_CLOSURE_HOLD=5; base=deeper ;;
  chold5r) export APPROACH_CLOSURE_HOLD=5 APPROACH_TRY_RESEED=1; base=deeperr ;;
  holders) export APPROACH_STACK_LEVELS=holders; base=deeper ;;
  holdersr) export APPROACH_STACK_LEVELS=holders APPROACH_TRY_RESEED=1; base=deeperr ;;
  flowlev2) export APPROACH_FLOW_CAP=8 APPROACH_FLOW_RECENT=count APPROACH_STACK_LEVELS=free; base=deeper ;;
  flowlev2r) export APPROACH_FLOW_CAP=8 APPROACH_FLOW_RECENT=count APPROACH_STACK_LEVELS=free APPROACH_TRY_RESEED=1; base=deeperr ;;
  flow2) export APPROACH_FLOW_CAP=8 APPROACH_FLOW_RECENT=count; base=deeper ;;
  lev) export APPROACH_STACK_LEVELS=free; base=deeper ;;
  levr) export APPROACH_STACK_LEVELS=free APPROACH_TRY_RESEED=1; base=deeperr ;;
  flowc) export APPROACH_FLOW_CAP=8; base=deeper ;;
  flowcr) export APPROACH_FLOW_CAP=8 APPROACH_TRY_RESEED=1; base=deeperr ;;
  flowlev) export APPROACH_FLOW_CAP=8 APPROACH_STACK_LEVELS=free; base=deeper ;;
  flowlevr) export APPROACH_FLOW_CAP=8 APPROACH_STACK_LEVELS=free APPROACH_TRY_RESEED=1; base=deeperr ;;
  *) exit 1 ;;
esac
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for a in "$@"; do
  out=$E/${arm}_${SET}_$a
  [ -f $out.csv ] && continue
  pgrep -f -- "--out $out\$" > /dev/null && continue
  .venv/bin/python -m approach.ai.pupil fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $arm $SET $a: $(python3 -c "
import csv; f=lambda r: int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
g=lambda p: (lambda r: ' '.join(str(x) for x in (r['landed']+'/'+r['arrivals'], f(r), r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'])))(list(csv.DictReader(open(p)))[0])
print(g('$out.csv'), '| standard:', g('$R/${base}_${SET}_$a.csv'))" 2>&1)" >> $E/eval.log
done
echo "$(date -u '+%F %T') chain done: $arm $SET" >> $E/eval.log
