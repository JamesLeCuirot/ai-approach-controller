#!/bin/bash
# The network kept alone with departures, other traffic and the departure controller, on the eight busiest hours
# (aac-order at the departure-controller commit; nothing else flies from there). bash alone.sh <sessions...>
cd /home/user/aac-order || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/depctl
export PYTHONWARNINGS=ignore
for a in "$@"; do
  out=$E/alone_$a; [ -f $out.csv ] && continue
  nice -n 5 .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 48 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') alone, departure control, $a: $(grep "^{'session'" $out.log | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'departure_wait[a-z_]*': [0-9.]*\|'departure[s]*_held[a-z_]*': [0-9.]*\|'losses_with_[a-z]*': [0-9]*" | tr '\n' ' ')" >> $E/eval.log
done
