#!/bin/bash
# The whole arrangement on the busy practice sessions, trying before it speaks, from the frozen worktree
# /home/user/aac-order-fly (wip/stack-order 0e66a7e): the network kept, with the fifth taught network answering while a
# surprise is told (--surprise-model), a change of runway unseen by the networks (--change-unseen), the look for an
# emergency (--weigh-emergency 1), and in the safety check one level to one aircraft in a stack
# (APPROACH_STACK_LEVELS=1) and, if ORDER is set, the stack-order rule (APPROACH_STACK_ORDER=$ORDER).
# ORDER=bottom bash whole.sh <tag> <practice|emergency|closed|rate|storms|change> <sessions...>
cd /home/user/aac-order-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
E=$SC/whole
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER
export APPROACH_STACK_LEVELS=1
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
