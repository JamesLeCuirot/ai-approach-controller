#!/bin/bash
# The ladder network (pupil_60_ladder) flown alone (no trying) on the eight busiest practice hours, stack order
# counted; beside $SC/order/alone_kept_practice_off_<n> (the network kept, alone, the same counts).
cd /home/user/aac-lad || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; L=$SC/ladder
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER
for a in "$@"; do
  out=$L/alone_ladder_$a; [ -f $out.csv ] && continue
  nice -n 5 .venv/bin/python -m approach.ai.pupil fly --model runs/pupil/pupil_60_ladder.pt --no-surprise-model --sessions 48 --descents by_speed --slowing needed --stack-order --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') ladder alone $a: $(grep "^{'session'" $out.log | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'stack_exits[a-z_]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $L/alone.log
done
echo "$(date -u '+%F %T') ladder alone done: $*" >> $L/alone.log
