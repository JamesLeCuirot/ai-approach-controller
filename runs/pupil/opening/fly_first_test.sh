#!/bin/bash
# The opening network (pupil_63_opening) flown from handover (no bottom rule) with trying, its pair for rate and
# closures as the standard's, on the sessions where the network kept lost separation flying from handover; and the
# network kept the same way on ordinary session 35. From the frozen worktree /home/user/aac-corr-rec (7207d24).
#   bash eval.sh <opening|kept> "<arm> <session>" ...   -> $SC/opening/<who>_<arm>_<n>.csv
cd "${WORKTREE:?a worktree of wip/stack-order at 7207d24}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; F=$SC/teach/fit; E=$SC/opening
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
who=$1; shift
case $who in
  opening) m="--model runs/pupil/pupil_63_opening.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes" ;;
  kept) m="--model kept" ;;
  *) exit 1 ;;
esac
for job in "$@"; do
  set -- $job; arm=$1; a=$2
  case $arm in
    practice) more="" ;; emergency) more="--emergency 20 0.9" ;; rate) more="--rate 10 40 6" ;;
    closed) more="--closed 20 30" ;; storms) more="--storms 2 --crews-avoid" ;; change) more="--change 25" ;;
  esac
  out=$E/${who}_${arm}_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly $m --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --from-handover $more --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $who $arm $a: $(grep "^{'session'" $out.log | tail -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'stack_exits_out_of_turn': [0-9]*\|'stack_exits_from_above': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') $who done" >> $E/eval.log
