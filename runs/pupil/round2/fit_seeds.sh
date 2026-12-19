#!/bin/bash
# Teaching round 2, the controls: the standard's own fit (pupil_64_trial: from pupil_32_hard_hours, five lessons,
# 4 passes) done again with seed 0 (should give pupil_64_trial to the last bit) and with seeds 1 and 2: the same
# lessons, other draws. They show how much a network changes from one fit to the next with nothing else changed.
# From the frozen worktree /home/user/aac-fit2 (1336dd2). One fit at a time. bash fit_seeds.sh [seed ...] (default 0 1 2)
cd "${WORKTREE:-/home/user/aac-fit2}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; R=$SC/teach/rec; N=$SC/round2/nets; E=$SC/round2
export PYTHONWARNINGS=ignore
LES="$R/s6_alone.npz $R/s7_aboard.npz $R/s8_hard_aboard.npz $R/s30_alone_trial.npz $R/s31_aboard_trial.npz"
for s in ${@:-0 1 2}; do
  out=$N/std_seed$s
  [ -f $out.pt ] && continue
  while pgrep -f "approach.ai.pupil fit" > /dev/null; do sleep 60; done
  echo "$(date -u '+%F %T') fit std_seed$s begins" >> $E/eval.log
  .venv/bin/python -m approach.ai.pupil fit --data $LES --start runs/pupil/pupil_32_hard_hours.pt --epochs 4 --seed $s --out $out.tmp.pt > $out.log 2>&1 && mv $out.tmp.pt $out.pt || { echo "$(date -u '+%F %T') fit std_seed$s FAILED" >> $E/eval.log; exit 1; }
  cp runs/pupil/pupil_32_hard_hours.teacher.json $out.teacher.json
  echo "$(date -u '+%F %T') fit std_seed$s done: $(tail -1 $out.log | cut -c1-120) | same as pupil_64_trial: $(.venv/bin/python -c "
import torch
a=torch.load('$out.pt'); b=torch.load('runs/pupil/pupil_64_trial.pt')
print(all(torch.equal(a[k], b[k]) for k in a), round(max(float((a[k].float()-b[k].float()).abs().max()) for k in a), 4))")" >> $E/eval.log
done
