#!/bin/bash
# Stages 4-6 with the OPENING network (pupil_63_opening, its pair as the standard's), as s46 flew the network kept: with the
# network flying every arrival from its handover (--from-handover) and the bottom rule (APPROACH_STACK_ORDER=bottom),
# on the eight busiest practice sessions of each surprise; from the frozen worktree /home/user/aac-corr-rec (7207d24).
# bash fly.sh <arm> <sessions...> -> <arm>_session_<n>.csv; compare the arrangement's flights (runs/pupil/arrangement).
cd "${WORKTREE:?a worktree of wip/stack-order at 7207d24}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/s46o
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
export APPROACH_STACK_ORDER=bottom
arm=$1; shift
case $arm in
  emergency) more="--emergency 20 0.9" ;;
  rate) more="--rate 10 40 6" ;;
  closed) more="--closed 20 30" ;;
  storms) more="--storms 2 --crews-avoid" ;;
  change) more="--change 25" ;;
  *) exit 1 ;;
esac
for a in "$@"; do
  out=$E/${arm}_session_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model runs/pupil/pupil_63_opening.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --from-handover $more --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $arm practice $a: $(grep "^{'session'" $out.log | tail -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'stack_exits': [0-9]*\|'stack_exits_out_of_turn': [0-9]*\|'stack_exits_from_above': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') $arm done: $*" >> $E/eval.log
