#!/bin/bash
# The third fit: the emergency lesson made stronger. From a network already taught the surprises (or the one kept),
# over a third of each of the second fit's sets and the emergency hours (s18 s19 s20: busy and hard hours, an
# emergency in every session, drawn from the back of the queue), an emergency aircraft's answers counting several
# times. Run from the branch wip/emergency-lesson (aac-urg).
#   bash fit3.sh <name> <epochs> <start.pt> <urgent weight>      (never two fits at once)
cd /home/user/aac-urg || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
R=$SC/teach/rec; F=$SC/teach/fit
export PYTHONWARNINGS=ignore
name=$1; epochs=${2:-3}; start=${3:-runs/pupil/pupil_32_hard_hours.pt}; weight=${4:-5}
pgrep -f "approach.ai.pupil fit" > /dev/null && { echo "$(date -u '+%F %T') fit $name NOT STARTED: a fit is running" >> $F/fit.log; exit 1; }
sets=""
for pair in s1_alone_surprises:0.3 s3_aboard_surprises:0.3 s4_hard_aboard_surprises:0.3 s7_aboard:0.3 s15_alone_closures:0.3 \
            s16_aboard_closures:0.3 s12_alone_weather:0.3 s13_aboard_weather:0.3 s14_hard_aboard_weather:0.3 \
            s18_alone_emergencies:0.8 s19_aboard_emergencies:0.8 s20_hard_aboard_emergencies:0.7; do
  s=${pair%%:*}; share=${pair#*:}; tag=sub$(echo $share | tr -d .)
  if [ ! -f $R/$s.npz ]; then
    [ $s = s14_hard_aboard_weather ] && { echo "$(date -u '+%F %T') fit $name: without $s (not recorded)" >> $F/fit.log; continue; }
    echo "$(date -u '+%F %T') fit $name NOT STARTED: $s.npz is missing" >> $F/fit.log; exit 1
  fi
  [ -f $R/${tag}_$s.npz ] || .venv/bin/python $SC/teach/subset.py $R/$s.npz $R/${tag}_$s.npz $share >> $F/subsets.log 2>&1
  sets="$sets $R/${tag}_$s.npz"
done
echo "$(date -u '+%F %T') fit $name begins: $epochs passes from $(basename $start), an emergency's answers counting $weight times; three tenths of the second fit's sets and the emergency hours s18 s19 s20" >> $F/fit.log
.venv/bin/python -m approach.ai.pupil fit --data $sets --start $start --epochs $epochs --urgent-weight $weight --out $F/$name.pt > $F/$name.log 2>&1
cp runs/pupil/teacher_weather/teacher_with_priority_closures_and_weather.json $F/$name.teacher.json
echo "$(date -u '+%F %T') fit $name done: $(tail -1 $F/$name.log | cut -c1-300)" >> $F/fit.log
