#!/bin/bash
# The change-of-runway lesson (a candidate): the teacher (teacher_change.json: the closures teacher with adopt_holders)
# recorded in the decided world with a change of runway drawn into nine sessions in ten (teach --changes 0.9, between
# minutes 15 and 40, --change-holds), a network fitted from the trial-world network over its lessons and these, then
# flown on the eight busiest change hours with --change-holds. From a frozen worktree at 27d4a42 or later.
cd "${WORKTREE:-/home/user/aac-t43-fly}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; R=$SC/teach/rec; F=$SC/teach/fit; E=$SC/chg_lesson
mkdir -p $E
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
B=runs/pupil/pupil_64_trial.pt
T="--planner $SC/teach/teacher_change.json --descents by_speed --slowing needed --from-handover --pressed needed --departures --departure-control --changes 0.9 --change-holds"
rec() {
  name=$1; shift
  [ -f $R/$name.npz ] && return
  s=$(date +%s)
  .venv/bin/python -m approach.ai.pupil teach $T "$@" --out $R/$name.npz > $R/$name.log 2>&1
  echo "$(date -u '+%F %T') $name: $(( ($(date +%s) - s) / 60 )) min | $(grep TOTAL $R/$name.log | cut -c7-200)" >> $E/eval.log
}
rec s32_alone_change --seed 8171 --sessions 100 --busy 3 &
rec s33_aboard_change --seed 8172 --sessions 100 --noise 0.08 --pupil $B --busy 13 --drill 0.008 &
wait
for s in s32_alone_change s33_aboard_change; do [ -f $R/$s.npz ] || { echo "$(date -u '+%F %T') fit NOT STARTED: $s missing" >> $E/eval.log; exit 1; }; done
while pgrep -f "approach.ai.pupil fit" > /dev/null; do sleep 60; done
name=pupil_65_change
if [ ! -f $F/$name.pt ]; then
  echo "$(date -u '+%F %T') fit $name begins" >> $E/eval.log
  .venv/bin/python -m approach.ai.pupil fit --data $R/s6_alone.npz $R/s7_aboard.npz $R/s8_hard_aboard.npz $R/s30_alone_trial.npz $R/s31_aboard_trial.npz $R/s32_alone_change.npz $R/s33_aboard_change.npz --start $B --epochs 4 --out $F/$name.pt > $F/$name.log 2>&1
  echo "$(date -u '+%F %T') fit $name done: $(tail -1 $F/$name.log | cut -c1-160)" >> $E/eval.log
  cp runs/pupil/pupil_32_hard_hours.teacher.json $F/$name.teacher.json
fi
[ -f $F/$name.pt ] || exit 1
for a in 35 17 6 7 10 20 28 24; do
  out=$E/change_holds_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model $F/$name.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --change 25 --change-holds --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') change holds $a: $(grep "^{'session'" $out.log | tail -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') change lesson flown" >> $E/eval.log
