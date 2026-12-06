#!/bin/bash
# A network flying ALONE (no trying: a minute a session) on busy practice sessions, from the head of the line
# (wip/priority-room, aac-room): bash alone2.sh <model.pt|kept> <tag> <practice|emergency|closed|rate|storms|change> <sessions...>
cd /home/user/aac-room || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN
model=$1; tag=$2; arm=$3; shift 3
case $arm in
  practice) more="" ;;
  emergency) more="--emergency 20 0.9" ;;
  rate) more="--rate 10 40 6" ;;
  closed) more="--closed 20 30" ;;
  storms) more="--storms 2 --crews-avoid" ;;
  change) more="--change 25" ;;
  *) exit 1 ;;
esac
for a in "$@"; do
  out=$SC/teach/alone4/${tag}_s${a}_${arm}
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model $model --sessions 48 --steady 2 --descents by_speed --slowing needed --stack-order $more --part $a $((a + 1)) --out $out > $out.log 2>&1
done
echo "$(date -u '+%F %T') $tag $arm alone done: $*" >> $SC/teach/alone4/alone.log
