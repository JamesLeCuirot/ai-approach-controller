#!/bin/bash
# The stack-order rule flown alone (no trying), a minute a session: bash alone.sh <kept|pair> <arm> <sessions...>
# the variant "built" only (off, first and bottom are flown by alone.sh)
cd /home/user/aac-order || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
O=$SC/order
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER
who=$1; arm=$2; shift 2
case $arm in
  practice) more="" ;;
  emergency) more="--emergency 20 0.9" ;;
  rate) more="--rate 10 40 6" ;;
  closed) more="--closed 20 30" ;;
  *) echo "which arm?"; exit 1 ;;
esac
[ $who = pair ] && more="$more --surprise-model $SC/teach/fit/pupil_54_no_weather.pt"
n=0
for a in "$@"; do
  for o in built; do
    out=$O/alone_${who}_${arm}_${o}_${a}
    [ -f $out.csv ] && continue
    if [ $o = off ]; then unset APPROACH_STACK_ORDER; else export APPROACH_STACK_ORDER=$o; fi
    .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 48 --descents by_speed --slowing needed --stack-order $more --part $a $((a + 1)) --out $out > $out.log 2>&1 &
  done
  n=$((n + 1)); [ $((n % 3)) = 0 ] && wait
done
wait
echo "$(date -u '+%F %T') $who $arm done: $*" >> $O/alone.log
