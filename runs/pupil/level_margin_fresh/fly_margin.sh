#!/bin/bash
# The level margin and catch-up (--level-margin 300 --catch-up 300, the 6 December "safeguards", off) in the standard
# of 12 December, on the hold area's first fresh hours: closed (seed 9401, 16 h; against $SC/stock2/closed_<s> and
# $SC/hold/closed_<s>) and change (seed 9305, 32 h; against $SC/fresh2/carry_change_<s> and $SC/hold/change_<s>).
# From /home/user/aac-hold-fly (c69fbab), hold area off. bash fly_margin.sh "<arm> <sessions...>" ...
cd /home/user/aac-hold-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/margin
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for spec in "$@"; do
  set -- $spec; arm=$1; shift
  case $arm in
    closed) more="--seed 9401 --sessions 16 --closures 1"; base=$SC/stock2/closed; hold=$SC/hold/closed ;;
    change) more="--seed 9305 --sessions 32 --change 25"; base=$SC/fresh2/carry_change; hold=$SC/hold/change ;;
    *) continue ;;
  esac
  for a in "$@"; do
    out=$E/${arm}_$a
    [ -f $out.csv ] && continue
    pgrep -f -- "--out $out\$" > /dev/null && continue
    .venv/bin/python -m approach.ai.pupil fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --level-margin 300 --catch-up 300 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') margin $arm $a: $(python3 -c "
import csv; f=lambda r: int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
g=lambda p: (lambda r: ' '.join(str(x) for x in (r['landed'], f(r), r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'])))(list(csv.DictReader(open(p)))[0])
print(g('$out.csv'), '| standard:', g('${base}_$a.csv'), '| hold:', g('${hold}_$a.csv'))" 2>&1)" >> $E/eval.log
  done
done
echo "$(date -u '+%F %T') chain done: $*" >> $E/eval.log
