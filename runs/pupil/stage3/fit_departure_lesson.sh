#!/bin/bash
# Stage 3, the departure lesson: waits for the two recordings, then fits pupil_61_departures from the network kept
# over the ordinary busy and hard hours (s6, s7, s8) and the departure hours (s24, s25), 4 passes, from the frozen
# worktree /home/user/aac-dep-rec (e3977ec: the network sees the departures' columns). Then flies it and the network
# kept alone on the eight busiest practice hours with departures (alone.sh). Never two fits at once.
cd /home/user/aac-dep-rec || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; R=$SC/teach/rec; F=$SC/teach/fit
export PYTHONWARNINGS=ignore
while pgrep -f "deplesson/record.sh" > /dev/null; do sleep 60; done
for s in s24_alone_departures s25_aboard_departures; do
  [ -f $R/$s.npz ] || { echo "$(date -u '+%F %T') fit pupil_61_departures NOT STARTED: $s.npz is missing" >> $F/fit.log; exit 1; }
done
while pgrep -f "approach.ai.pupil fit" > /dev/null; do sleep 60; done
name=pupil_61_departures
echo "$(date -u '+%F %T') fit $name begins: 4 passes from the network kept, ordinary busy and hard hours and the departure hours" >> $F/fit.log
.venv/bin/python -m approach.ai.pupil fit --data $R/s6_alone.npz $R/s7_aboard.npz $R/s8_hard_aboard.npz $R/s24_alone_departures.npz $R/s25_aboard_departures.npz --start runs/pupil/pupil_32_hard_hours.pt --epochs 4 --out $F/$name.pt > $F/$name.log 2>&1
echo "$(date -u '+%F %T') fit $name done: $(tail -1 $F/$name.log | cut -c1-300)" >> $F/fit.log
cp $SC/depgap/teacher_gaps.json $F/$name.teacher.json
bash $SC/deplesson/alone.sh 35 17 6 7 10 20 28 24
