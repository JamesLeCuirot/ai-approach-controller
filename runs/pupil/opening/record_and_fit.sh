#!/bin/bash
# The opening lesson: record the teacher from each arrival's handover (teach --from-handover), fit pupil_63_opening
# from the network kept over its ordinary lessons and these, then fly it with trying from handover on the sessions the
# network kept lost separation in when flying from handover. From the frozen worktree /home/user/aac-corr-rec (7207d24).
cd "${WORKTREE:?a worktree of wip/stack-order at 7207d24}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; R=$SC/teach/rec; F=$SC/teach/fit; E=$SC/opening
export PYTHONWARNINGS=ignore
K=runs/pupil/pupil_32_hard_hours.pt
T="--descents by_speed --slowing needed --from-handover"
rec() {
  name=$1; shift
  [ -f $R/$name.npz ] && return
  s=$(date +%s)
  .venv/bin/python -m approach.ai.pupil teach $T "$@" --out $R/$name.npz > $R/$name.log 2>&1
  echo "$(date -u '+%F %T') $name: $(( ($(date +%s) - s) / 60 )) min | $(grep TOTAL $R/$name.log | cut -c7-200)" >> $E/eval.log
}
rec s28_alone_opening --seed 8151 --sessions 100 --busy 3 &
rec s29_aboard_opening --seed 8152 --sessions 100 --noise 0.08 --pupil $K --busy 13 --drill 0.008 &
wait
for s in s28_alone_opening s29_aboard_opening; do [ -f $R/$s.npz ] || { echo "$(date -u '+%F %T') fit NOT STARTED: $s missing" >> $E/eval.log; exit 1; }; done
while pgrep -f "approach.ai.pupil fit" > /dev/null; do sleep 60; done
name=pupil_63_opening
echo "$(date -u '+%F %T') fit $name begins" >> $E/eval.log
.venv/bin/python -m approach.ai.pupil fit --data $R/s6_alone.npz $R/s7_aboard.npz $R/s8_hard_aboard.npz $R/s28_alone_opening.npz $R/s29_aboard_opening.npz --start $K --epochs 4 --out $F/$name.pt > $F/$name.log 2>&1
echo "$(date -u '+%F %T') fit $name done: $(tail -1 $F/$name.log | cut -c1-200)" >> $E/eval.log
cp runs/pupil/pupil_32_hard_hours.teacher.json $F/$name.teacher.json
