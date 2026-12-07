#!/bin/bash
# The planner alone (fly --share 1) on the eight busiest hours with departures: as it stands (plan_) and leaving
# departure gaps (gaps_). From /home/user/aac-order (uncommitted rules.py edit; nothing else flies from there).
cd /home/user/aac-order || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/depgap
export PYTHONWARNINGS=ignore
for a in "$@"; do for arm in plan gaps; do
  out=$E/${arm}_$a; [ -f $out.csv ] && continue
  extra=""; [ $arm = gaps ] && extra="--planner $E/teacher_gaps.json"
  nice -n 5 .venv/bin/python -m approach.ai.pupil fly --model kept --share 1 --sessions 48 --descents by_speed --slowing needed --stack-order --departures $extra --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$arm $a $(grep "^{'session'" $out.log | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'departure_wait[a-z_]*': [0-9.]*\|'losses_with_departures': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done; done
