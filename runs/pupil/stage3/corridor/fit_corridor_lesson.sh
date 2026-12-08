#!/bin/bash
# Waits for the corridor recordings, fits pupil_62_corridor from the network kept (s6 s7 s8 + s26 s27, 4 passes), then
# flies it and the network kept alone on the eight busiest hours (departures, departure controller, other traffic),
# then with trying. Never two fits at once.
cd /home/user/aac-corr-rec || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; R=$SC/teach/rec; F=$SC/teach/fit; E=$SC/corrlesson
export PYTHONWARNINGS=ignore
while pgrep -f "corrlesson/record.sh" > /dev/null; do sleep 60; done
for s in s26_alone_corridor s27_aboard_corridor; do [ -f $R/$s.npz ] || { echo "$(date -u '+%F %T') fit pupil_62_corridor NOT STARTED: $s missing" >> $F/fit.log; exit 1; }; done
while pgrep -f "approach.ai.pupil fit" > /dev/null; do sleep 60; done
name=pupil_62_corridor
echo "$(date -u '+%F %T') fit $name begins" >> $F/fit.log
.venv/bin/python -m approach.ai.pupil fit --data $R/s6_alone.npz $R/s7_aboard.npz $R/s8_hard_aboard.npz $R/s26_alone_corridor.npz $R/s27_aboard_corridor.npz --start runs/pupil/pupil_32_hard_hours.pt --epochs 4 --out $F/$name.pt > $F/$name.log 2>&1
echo "$(date -u '+%F %T') fit $name done: $(tail -1 $F/$name.log | cut -c1-300)" >> $F/fit.log
cp $SC/corr/teacher_corridor.json $F/$name.teacher.json
for a in 35 17 6 7 10 20 28 24; do
  out=$E/alone_corr_$a; [ -f $out.csv ] || .venv/bin/python -m approach.ai.pupil fly --model $F/$name.pt --no-surprise-model --sessions 48 --descents by_speed --slowing needed --departures --departure-control --others --part $a $((a + 1)) --out $out > $out.log 2>&1
  out=$E/alone_kept_$a; [ -f $out.csv ] || .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 48 --descents by_speed --slowing needed --departures --departure-control --others --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') alone $a: corr $(grep "^{'session'" $E/alone_corr_$a.log | grep -o "'separation_losses': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'departure_wait_min': [0-9.]*\|'departures_held': [0-9]*\|'departure_held_min': [0-9.]*" | cut -d: -f2 | tr '\n' ' ') | kept $(grep "^{'session'" $E/alone_kept_$a.log | grep -o "'separation_losses': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'departure_wait_min': [0-9.]*\|'departures_held': [0-9]*\|'departure_held_min': [0-9.]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') alone done" >> $E/eval.log
