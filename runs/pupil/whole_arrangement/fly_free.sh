#!/bin/bash
# The arrangement with a chosen stack-level rule, trying before it speaks, from the frozen worktree
# /home/user/aac-free-fly (wip/stack-order with APPROACH_STACK_LEVELS=free): the network kept, the fifth taught network
# answering while a surprise is told, a change of runway unseen, the look for an emergency.
# LEVELS=free|left|1|none ORDER=bottom bash fly.sh <tag> <practice|emergency|closed|rate|storms|change> <sessions...>
cd /home/user/aac-free-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
E=${OUT:-$SC/left}
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER
[ -n "$LEVELS" ] && [ "$LEVELS" != none ] && export APPROACH_STACK_LEVELS=$LEVELS
[ -n "$ORDER" ] && export APPROACH_STACK_ORDER=$ORDER
tag=$1; arm=$2; shift 2
case $arm in
  practice) more="" ;;
  emergency) more="--emergency 20 0.9" ;;
  rate) more="--rate 10 40 6" ;;
  closed) more="--closed 20 30" ;;
  storms) more="--storms 2 --crews-avoid" ;;
  change) more="--change 25 --change-unseen" ;;
  *) echo "which arm?"; exit 1 ;;
esac
for a in "$@"; do
  out=$E/${tag}_session_${a}_${arm}
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --surprise-model $SC/teach/fit/pupil_54_no_weather.pt --weigh-emergency 1 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $tag $arm session $a: $(grep TOTAL $out.log | cut -c7-220)" >> $E/eval.log
done
echo "$(date -u '+%F %T') $tag $arm done: $*" >> $E/eval.log
