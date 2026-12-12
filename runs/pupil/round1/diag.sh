#!/bin/bash
# Why round 1's network held more: two fits, one after the other (never two at once), then each flies the eight
# busiest closed-runway hours against the standard. control: pupil_64_trial taught 4 more passes on its own lessons, no
# round. ordinary: the round without the surprise network's steps and tries (tools/ordinary_only.py). Resumable.
cd /home/user/aac-built-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/round1; R=$SC/teach/rec; L=$E/learn2
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_INTERCEPT_MAX_DEG
LES="$R/s6_alone.npz $R/s7_aboard.npz $R/s8_hard_aboard.npz $R/s30_alone_trial.npz $R/s31_aboard_trial.npz"
if [ ! -f $L/pupil_control.pt ]; then
  .venv/bin/python -m approach.ai.pupil fit --data $LES --start runs/pupil/pupil_64_trial.pt --epochs 4 --out $L/control.tmp.pt > $L/fit_control.log 2>&1 && mv $L/control.tmp.pt $L/pupil_control.pt || { echo "$(date -u '+%F %T') diag: control fit failed" >> $E/eval.log; exit 1; }
  echo "$(date -u '+%F %T') diag: control fit done" >> $E/eval.log
fi
if [ ! -f $L/pupil_66_ordinary.pt ]; then
  .venv/bin/python -m approach.ai.pupil fit --data $LES $L/round1_ordinary.npz --tried $L/round1_ordinary.npz --held-weight 10 --start runs/pupil/pupil_64_trial.pt --epochs 4 --out $L/ord.tmp.pt > $L/fit_ordinary.log 2>&1 && mv $L/ord.tmp.pt $L/pupil_66_ordinary.pt || { echo "$(date -u '+%F %T') diag: ordinary fit failed" >> $E/eval.log; exit 1; }
  echo "$(date -u '+%F %T') diag: ordinary fit done $(tail -1 $L/fit_ordinary.log | grep -o "tries_kept_out.*" | cut -c1-200)" >> $E/eval.log
fi
fly1() {  # <name> <session...>
  name=$1; shift
  for a in "$@"; do
    out=$L/${name}_closed_$a
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly --model $L/pupil_${name}.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --closed 20 30 --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') diag $name closed $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
print(r['landed'], r['separation_losses'], r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'], '| held', r['held_stack_exits'], r['held_stack_exits_out_of_turn'], r['held_stack_exits_from_above'])" 2>&1)" >> $E/eval.log
  done
}
fly1 control 35 17 6 7 & fly1 control 10 20 28 24 & fly1 66_ordinary 35 17 6 7 & fly1 66_ordinary 10 20 28 24 &
wait
echo "$(date -u '+%F %T') diag done" >> $E/eval.log
