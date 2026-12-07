#!/bin/bash
# The fifth fit: everything but the weather. From the network KEPT: emergencies and landing rates, closures with
# waiting levels, the emergency hours, ordinary busy hours with the network aboard, and (TAKEOVER=1) the takeover
# hours that have no storm cells. No hour with storm cells in it: with crews that go round cells themselves the
# network kept, trying before it speaks, had no aircraft into a cell and no loss of separation where the network
# taught the weather had a loss, a go-around and five minutes an arrival more (practice session 17, 6 December).
# Run from the branch wip/priority-room (aac-room).
#   TAKEOVER=1 bash fit5.sh <name> <epochs> <urgent weight>      (never two fits at once)
cd /home/user/aac-room || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
R=$SC/teach/rec; F=$SC/teach/fit
export PYTHONWARNINGS=ignore
name=$1; epochs=${2:-5}; weight=${3:-5}
pgrep -f "approach.ai.pupil fit" > /dev/null && { echo "$(date -u '+%F %T') fit $name NOT STARTED: a fit is running" >> $F/fit.log; exit 1; }
pairs="s1_alone_surprises:0.35 s3_aboard_surprises:0.35 s4_hard_aboard_surprises:0.35 s7_aboard:0.5 s15_alone_closures:0.5 s16_aboard_closures:0.5 s17_hard_aboard_closures:0.4 s18_alone_emergencies:0.3 s19_aboard_emergencies:0.3 s20_hard_aboard_emergencies:0.3"
[ "${TAKEOVER:-0}" = 1 ] && pairs="$pairs s21_takeover_busy:1 s22_takeover_hard:1"
sets=""
for pair in $pairs; do
  s=${pair%%:*}; share=${pair#*:}; tag=sub$(echo $share | tr -d .)
  [ -f $R/$s.npz ] || { echo "$(date -u '+%F %T') fit $name NOT STARTED: $s.npz is missing" >> $F/fit.log; exit 1; }
  if [ "$share" = 1 ]; then sets="$sets $R/$s.npz"; continue; fi
  [ -f $R/${tag}_$s.npz ] || .venv/bin/python $SC/teach/subset.py $R/$s.npz $R/${tag}_$s.npz $share >> $F/subsets.log 2>&1
  sets="$sets $R/${tag}_$s.npz"
done
echo "$(date -u '+%F %T') fit $name begins: $epochs passes from the network kept, no weather hours, takeover hours ${TAKEOVER:-0}, an emergency's answers counting $weight times" >> $F/fit.log
.venv/bin/python -m approach.ai.pupil fit --data $sets --start runs/pupil/pupil_32_hard_hours.pt --epochs $epochs --urgent-weight $weight --out $F/$name.pt > $F/$name.log 2>&1
python3 - <<PY
import json
p = json.load(open("runs/pupil/teacher_weather/teacher_with_priority_closures_and_weather.json"))
p.pop("weather", None)  # (its teacher's settings: the planner does not plan round weather)
json.dump(p, open("$F/$name.teacher.json", "w"), indent=1)
PY
echo "$(date -u '+%F %T') fit $name done: $(tail -1 $F/$name.log | cut -c1-300)" >> $F/fit.log
