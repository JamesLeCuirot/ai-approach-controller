#!/bin/bash
# The trial-world lesson (a candidate): the teacher recorded in the decided world (trial world, departures and the
# departure controller, from handover), a network fitted from the network kept over its ordinary lessons and these,
# then flown on the 48 practice hours in the decided setup. From the frozen worktree /home/user/aac-int-fly (1114599).
cd "${WORKTREE:?a worktree of wip/stack-order at 1114599}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; R=$SC/teach/rec; F=$SC/teach/fit; E=$SC/trialles
export PYTHONWARNINGS=ignore
K=runs/pupil/pupil_32_hard_hours.pt
T="--descents by_speed --slowing needed --from-handover --pressed needed --departures --departure-control"
rec() {
  name=$1; shift
  [ -f $R/$name.npz ] && return
  s=$(date +%s)
  .venv/bin/python -m approach.ai.pupil teach $T "$@" --out $R/$name.npz > $R/$name.log 2>&1
  echo "$(date -u '+%F %T') $name: $(( ($(date +%s) - s) / 60 )) min | $(grep TOTAL $R/$name.log | cut -c7-200)" >> $E/eval.log
}
rec s30_alone_trial --seed 8161 --sessions 100 --busy 3 &
rec s31_aboard_trial --seed 8162 --sessions 100 --noise 0.08 --pupil $K --busy 13 --drill 0.008 &
wait
for s in s30_alone_trial s31_aboard_trial; do [ -f $R/$s.npz ] || { echo "$(date -u '+%F %T') fit NOT STARTED: $s missing" >> $E/eval.log; exit 1; }; done
while pgrep -f "approach.ai.pupil fit" > /dev/null; do sleep 60; done
name=pupil_64_trial
if [ ! -f $F/$name.pt ]; then
  echo "$(date -u '+%F %T') fit $name begins" >> $E/eval.log
  .venv/bin/python -m approach.ai.pupil fit --data $R/s6_alone.npz $R/s7_aboard.npz $R/s8_hard_aboard.npz $R/s30_alone_trial.npz $R/s31_aboard_trial.npz --start $K --epochs 4 --out $F/$name.pt > $F/$name.log 2>&1
  echo "$(date -u '+%F %T') fit $name done: $(tail -1 $F/$name.log | cut -c1-160)" >> $E/eval.log
  cp runs/pupil/pupil_32_hard_hours.teacher.json $F/$name.teacher.json
fi
[ -f $F/$name.pt ] || exit 1
ORDER_A="35 6 10 28 41 26 23 40 0 2 4 8 11 13 18 21 25 29 31 33 36 42 44 46"
ORDER_B="17 7 20 24 15 38 22 9 1 3 5 12 14 16 19 27 30 32 34 37 39 43 45 47"
bash $E/fly.sh $ORDER_A &
bash $E/fly.sh $ORDER_B &
wait
