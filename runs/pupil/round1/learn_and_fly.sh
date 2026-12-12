#!/bin/bash
# Self-improvement round 1, the learning: once the round's 80 hours are flown (fly.sh), its flights with at most one
# loss of separation are made ready (pupil tried: the steps as flown, every change tried; every sixth session kept
# out), the trial-world network learns on from them beside its own lessons (one fit, from pupil_64_trial, 4 passes,
# answers held after trying counting 10 times), and the new network flies in the standard of 11 December (with the
# pair, trying, the decided world, built) on the 48 practice hours and the eight busiest hours of each surprise:
# against the standard on the same hours ($SC/order/built_*). Nothing replaces the standard without the user.
# From /home/user/aac-built-fly (b1c76fa). bash learn_and_fly.sh
cd /home/user/aac-built-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/round1; R=$SC/teach/rec; L=$E/learn
mkdir -p $L
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_INTERCEPT_MAX_DEG
while pgrep -f "fly_round1.sh|approach.ai.pupil fit" > /dev/null; do sleep 60; done
keep=$(python3 -c "
import csv, glob
for f in sorted(glob.glob('$E/*_[0-9]*.csv')):
    r = list(csv.DictReader(open(f)))[0]
    if int(r['separation_losses']) <= 1: print(f[:-4])
")
echo "$(date -u '+%F %T') learn: $(echo $keep | wc -w) flights kept" >> $E/eval.log
if [ ! -f $L/round1.npz ]; then
.venv/bin/python -m approach.ai.pupil tried --flights $keep --out $L/round1.npz.tmp.npz > $L/tried.log 2>&1 && mv $L/round1.npz.tmp.npz $L/round1.npz || { echo "$(date -u '+%F %T') learn: tried failed" >> $E/eval.log; exit 1; }
echo "$(date -u '+%F %T') learn: tried $(tail -1 $L/tried.log | cut -c1-200)" >> $E/eval.log
fi
if [ ! -f $L/pupil_65_round1.pt ]; then
.venv/bin/python -m approach.ai.pupil fit --data $R/s6_alone.npz $R/s7_aboard.npz $R/s8_hard_aboard.npz $R/s30_alone_trial.npz $R/s31_aboard_trial.npz $L/round1.npz --tried $L/round1.npz --held-weight 10 --start runs/pupil/pupil_64_trial.pt --epochs 4 --out $L/pupil_65_round1.tmp.pt > $L/fit.log 2>&1 && mv $L/pupil_65_round1.tmp.pt $L/pupil_65_round1.pt || { echo "$(date -u '+%F %T') learn: fit failed" >> $E/eval.log; exit 1; }
fi
echo "$(date -u '+%F %T') learn: fit done $(tail -1 $L/fit.log | cut -c1-200)" >> $E/eval.log
fly1() {  # <arm> <session...>
  arm=$1; shift
  case $arm in
    ordinary) more="" ;; emergency) more="--emergency 20 0.9" ;; rate) more="--rate 10 40 6" ;; closed) more="--closed 20 30" ;;
    storms) more="--storms 2 --crews-avoid" ;; change) more="--change 25" ;;
  esac
  for a in "$@"; do
    out=$L/r1_${arm}_$a
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly --model $L/pupil_65_round1.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') r1 $arm $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
print(r['landed'], r['separation_losses'], r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'], '| held', r['held_stack_exits'], r['held_stack_exits_out_of_turn'], r['held_stack_exits_from_above'])" 2>&1)" >> $E/eval.log
  done
}
fly1 closed 35 17 6 7 & fly1 closed 10 20 28 24 & fly1 rate 35 17 6 7 & fly1 rate 10 20 28 24 &
wait
fly1 change 35 17 6 7 & fly1 change 10 20 28 24 & fly1 storms 35 17 6 7 & fly1 storms 10 20 28 24 &
wait
fly1 emergency 35 17 6 7 & fly1 emergency 10 20 28 24 & fly1 ordinary $(seq 0 15) & fly1 ordinary $(seq 16 31) &
wait
fly1 ordinary $(seq 32 47)
echo "$(date -u '+%F %T') learn and fly done" >> $E/eval.log
