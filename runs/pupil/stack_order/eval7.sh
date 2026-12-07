#!/bin/bash
# With trying, from wip/stack-order (aac-order), with the stack-order columns:
# ORDER=bottom|first LEVELS=1 EXTRA="..." bash eval7.sh <kept|pair> <tag> <practice|emergency|closed|rate|storms|change> <sessions...>
cd /home/user/aac-order-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
E=$SC/order
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER
[ -n "$ORDER" ] && export APPROACH_STACK_ORDER=$ORDER
[ "$LEVELS" = 1 ] && export APPROACH_STACK_LEVELS=1
who=$1; tag=$2; arm=$3; shift 3
case $arm in
  practice) more="" ;;
  emergency) more="--emergency 20 0.9" ;;
  rate) more="--rate 10 40 6" ;;
  closed) more="--closed 20 30" ;;
  storms) more="--storms 2 --crews-avoid" ;;
  change) more="--change 25" ;;
  *) echo "which arm?"; exit 1 ;;
esac
[ $who = pair ] && more="$more --surprise-model $SC/teach/fit/pupil_54_no_weather.pt"
for a in "$@"; do
  out=$E/${tag}_session_${a}_${arm}
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order $EXTRA $more --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $tag $arm session $a: $(grep TOTAL $out.log | cut -c7-220) | $(python3 - $out.csv <<'PY'
import csv, sys
r = [x for x in csv.DictReader(open(sys.argv[1])) if x.get("session", "").isdigit()]
if r:
    r = r[0]
    print("stack exits %s, out of turn %s, from above %s, kept back %s" % (r.get("stack_exits"), r.get("stack_exits_out_of_turn"), r.get("stack_exits_from_above"), r.get("kept_back_for_stack_order", "-")))
PY
)" >> $E/eval.log
done
echo "$(date -u '+%F %T') $tag $arm done: $*" >> $E/eval.log
