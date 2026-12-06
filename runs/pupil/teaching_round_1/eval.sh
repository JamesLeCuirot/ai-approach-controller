#!/bin/bash
# A network flown on practice sessions from the teaching branch, trying before it speaks:
# bash eval.sh <model.pt|kept> <tag> <arm> <sessions...>     arms: practice, emergency, rate, closed
cd /home/user/aac-close || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
E=$SC/teach/eval
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN
model=$1; tag=$2; arm=$3; shift 3
H="fly --model $model --sessions 48 --trying 2 --descents by_speed --slowing needed"
case $arm in
  practice) more="" ;;
  emergency) more="--emergency 20 0.9" ;;
  rate) more="--rate 10 40 6" ;;
  closed) more="--closed 20 30" ;;
  *) echo "which arm?"; exit 1 ;;
esac
for a in "$@"; do
  out=$E/${tag}_session_${a}_${arm}
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil $H $more --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $tag $arm session $a: $(grep TOTAL $out.log | cut -c7-220)" >> $E/eval.log
done
echo "$(date -u '+%F %T') $tag $arm done: $*" >> $E/eval.log
