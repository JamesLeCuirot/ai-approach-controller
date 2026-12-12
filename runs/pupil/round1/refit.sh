#!/bin/bash
# Round 1, learnt again the fair way: pupil_64_trial was fitted from pupil_32_hard_hours on five lessons for 4 passes
# (seeded, so a fit is repeatable). First that fit is repeated (repro: should give pupil_64_trial again); then the same
# with the round added (without the surprise network's steps and tries; answers held after trying counting 10 times):
# pupil_67_round1, the round the only difference. It flies the eight busiest closed-runway hours. Resumable.
cd /home/user/aac-built-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/round1; R=$SC/teach/rec; L=$E/learn3
mkdir -p $L
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_INTERCEPT_MAX_DEG
K=runs/pupil/pupil_32_hard_hours.pt
LES="$R/s6_alone.npz $R/s7_aboard.npz $R/s8_hard_aboard.npz $R/s30_alone_trial.npz $R/s31_aboard_trial.npz"
if [ ! -f $L/pupil_repro.pt ]; then
  .venv/bin/python -m approach.ai.pupil fit --data $LES --start $K --epochs 4 --out $L/repro.tmp.pt > $L/fit_repro.log 2>&1 && mv $L/repro.tmp.pt $L/pupil_repro.pt || { echo "$(date -u '+%F %T') refit: repro fit failed" >> $E/eval.log; exit 1; }
  echo "$(date -u '+%F %T') refit: repro done; same as pupil_64_trial: $(.venv/bin/python -c "
import torch
a=torch.load('$L/pupil_repro.pt'); b=torch.load('runs/pupil/pupil_64_trial.pt')
print(all(torch.equal(a[k], b[k]) for k in a), max(float((a[k].float()-b[k].float()).abs().max()) for k in a))")" >> $E/eval.log
fi
if [ ! -f $L/pupil_67_round1.pt ]; then
  .venv/bin/python -m approach.ai.pupil fit --data $LES $E/learn2/round1_ordinary.npz --tried $E/learn2/round1_ordinary.npz --held-weight 10 --start $K --epochs 4 --out $L/r67.tmp.pt > $L/fit_67.log 2>&1 && mv $L/r67.tmp.pt $L/pupil_67_round1.pt || { echo "$(date -u '+%F %T') refit: 67 fit failed" >> $E/eval.log; exit 1; }
  echo "$(date -u '+%F %T') refit: 67 fit done $(tail -1 $L/fit_67.log | grep -o "tries_kept_out.*" | cut -c1-200)" >> $E/eval.log
fi
fly1() {  # <arm> <session...>
  arm=$1; shift
  case $arm in
    ordinary) more="" ;; emergency) more="--emergency 20 0.9" ;; rate) more="--rate 10 40 6" ;; closed) more="--closed 20 30" ;;
    storms) more="--storms 2 --crews-avoid" ;; change) more="--change 25" ;;
  esac
  for a in "$@"; do
    out=$L/r67_${arm}_$a
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly --model $L/pupil_67_round1.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') r67 $arm $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
print(r['landed'], r['separation_losses'], r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'], '| held', r['held_stack_exits'], r['held_stack_exits_out_of_turn'], r['held_stack_exits_from_above'])" 2>&1)" >> $E/eval.log
  done
}
fly1 closed 35 17 & fly1 closed 6 7 & fly1 closed 10 20 & fly1 closed 28 24 &
wait
echo "$(date -u '+%F %T') refit closed done" >> $E/eval.log
