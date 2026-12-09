#!/bin/bash
# The 48 practice hours in the setup the user chose for the test hours (8 December): the network kept, trying with the
# turns away from traffic, from handover, departures + departure controller + other traffic, the trial world.
# arm "std" as decided; arm "safe" with the safeguards added (--level-margin 300 --catch-up 300), off since 7 December.
# From the frozen worktree /home/user/aac-int-fly (1114599). bash fly.sh <std|safe> <sessions...>
cd "${WORKTREE:?a worktree of wip/stack-order at 1114599}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/std3
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
arm=$1; shift
case $arm in std) more="";; safe) more="--level-margin 300 --catch-up 300";; *) exit 1;; esac
for a in "$@"; do
  out=$E/${arm}_session_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed $more --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $arm practice $a: $(grep "^{'session'" $out.log | head -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'departure_wait_min': [0-9.]*\|'departures_held': [0-9]*\|'departure_held_min': [0-9.]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') $arm done" >> $E/eval.log
