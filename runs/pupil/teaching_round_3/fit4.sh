#!/bin/bash
# The fourth fit: the way on from the network's own states. From the third fit's network, over the takeover hours
# (s21 s22 s23: a taught network flew to a drawn minute, then the teacher took the traffic over; whole), a quarter of
# each of the second fit's sets and four tenths of the emergency hours, an emergency's answers counting several times.
# Run from the branch wip/priority-room (aac-room).
#   bash fit4.sh <name> <epochs> <start.pt> <urgent weight>      (never two fits at once)
cd /home/user/aac-room || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
R=$SC/teach/rec; F=$SC/teach/fit
export PYTHONWARNINGS=ignore
name=$1; epochs=${2:-3}; start=${3:-$F/pupil_52_emergency_lesson.pt}; weight=${4:-5}
pgrep -f "approach.ai.pupil fit" > /dev/null && { echo "$(date -u '+%F %T') fit $name NOT STARTED: a fit is running" >> $F/fit.log; exit 1; }
sets=""
for pair in s21_takeover_busy:1 s22_takeover_hard:1 s23_takeover_weather:1 \
            s1_alone_surprises:0.25 s3_aboard_surprises:0.25 s4_hard_aboard_surprises:0.25 s7_aboard:0.25 s15_alone_closures:0.25 \
            s16_aboard_closures:0.25 s12_alone_weather:0.25 s13_aboard_weather:0.25 s14_hard_aboard_weather:0.25 \
            s18_alone_emergencies:0.4 s19_aboard_emergencies:0.4 s20_hard_aboard_emergencies:0.4; do
  s=${pair%%:*}; share=${pair#*:}; tag=sub$(echo $share | tr -d .)
  [ -f $R/$s.npz ] || { echo "$(date -u '+%F %T') fit $name NOT STARTED: $s.npz is missing" >> $F/fit.log; exit 1; }
  if [ "$share" = 1 ]; then sets="$sets $R/$s.npz"; continue; fi
  [ -f $R/${tag}_$s.npz ] || .venv/bin/python $SC/teach/subset.py $R/$s.npz $R/${tag}_$s.npz $share >> $F/subsets.log 2>&1
  sets="$sets $R/${tag}_$s.npz"
done
echo "$(date -u '+%F %T') fit $name begins: $epochs passes from $(basename $start), an emergency's answers counting $weight times; the takeover hours s21 s22 s23, a quarter of the second fit's sets, four tenths of the emergency hours" >> $F/fit.log
.venv/bin/python -m approach.ai.pupil fit --data $sets --start $start --epochs $epochs --urgent-weight $weight --out $F/$name.pt > $F/$name.log 2>&1
cp runs/pupil/teacher_weather/teacher_with_priority_closures_and_weather.json $F/$name.teacher.json
echo "$(date -u '+%F %T') fit $name done: $(tail -1 $F/$name.log | cut -c1-300)" >> $F/fit.log
