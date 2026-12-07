#!/bin/bash
# The departure network (pupil_61_departures) and the network kept, each alone (no trying), on the eight busiest
# practice hours with departures, from /home/user/aac-dep-rec (e3977ec). -> $SC/deplesson/alone_<net>_<n>
cd /home/user/aac-dep-rec || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/deplesson
export PYTHONWARNINGS=ignore
for a in "$@"; do for net in dep kept; do
  out=$E/alone_${net}_$a; [ -f $out.csv ] && continue
  if [ $net = dep ]; then m="--model $SC/teach/fit/pupil_61_departures.pt --no-surprise-model"; else m="--model kept"; fi
  nice -n 3 .venv/bin/python -m approach.ai.pupil fly $m --sessions 48 --descents by_speed --slowing needed --stack-order --departures --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $net alone with departures $a: $(grep "^{'session'" $out.log | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'departure_wait[a-z_]*': [0-9.]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done; done
echo "$(date -u '+%F %T') alone with departures done: $*" >> $E/eval.log
