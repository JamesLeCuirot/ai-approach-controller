#!/bin/bash
# Teaching round 2, the learning and the screen. Once the 48 lesson hours are recorded (fly.sh) and the seed controls
# fitted (fit_seeds.sh):
# - the lessons, from 5 minutes before each hour's change of runway to its end (tried --around-change-s 300), leaving
#   out sessions 8 and 23 (their real hours are among the 32 screening hours):
#   all_change.npz from every hour (its tries: what trying found better or worse among the changes it tried),
#   clean_change.npz from the hours with no loss of separation and no go-around (the network's own flying, with
#   trying's changes in it, where it handled the change cleanly);
# - two networks, each the standard's own fit (from pupil_32_hard_hours, five lessons, 4 passes, seed 0) with the
#   round added: r2t learns only the tries; r2c also learns the clean flying;
# - each flies the 32 change hours (fly_net32.sh), then the seed controls std_seed1 and std_seed2 do.
# Nothing replaces the standard without the user. From the frozen worktree /home/user/aac-fit3 (4f3b72d).
cd "${WORKTREE:-/home/user/aac-fit3}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/round2; N=$E/nets; R=$SC/teach/rec; L=$E/learn
mkdir -p $L $N
export PYTHONWARNINGS=ignore
log() { echo "$(date -u '+%F %T') $*" >> $E/eval.log; }
while pgrep -f round2_fly.sh > /dev/null || [ $(ls $E/change_*.csv 2>/dev/null | wc -l) -lt 48 ]; do
  pgrep -f round2_fly.sh > /dev/null || { log "learn: recording stopped with $(ls $E/change_*.csv | wc -l) of 48"; exit 1; }
  sleep 60
done
read all clean < <(python3 -c "
import csv
a, c = [], []
for k in range(48):
    if k in (8, 23): continue
    r = list(csv.DictReader(open('$E/change_%d.csv' % k)))[0]
    f = int(r['separation_losses']) + int(r.get('losses_with_departures') or 0) + int(r.get('losses_with_others') or 0)
    a.append('$E/change_%d' % k)
    if f == 0 and int(r['go_arounds']) == 0: c.append('$E/change_%d' % k)
print(','.join(a), ','.join(c))")
log "learn: $(echo $all | tr ',' ' ' | wc -w) hours, $(echo $clean | tr ',' ' ' | wc -w) clean"
for set in all clean; do
  [ -f $L/${set}_change.npz ] && continue
  .venv/bin/python -m approach.ai.pupil tried --flights $(eval echo \$$set | tr ',' ' ') --around-change-s 300 --out $L/${set}_change.tmp.npz > $L/tried_$set.log 2>&1 && mv $L/${set}_change.tmp.npz $L/${set}_change.npz || { log "learn: tried $set FAILED"; exit 1; }
  log "learn: tried $set $(tail -1 $L/tried_$set.log | cut -c1-260)"
done
LES="$R/s6_alone.npz $R/s7_aboard.npz $R/s8_hard_aboard.npz $R/s30_alone_trial.npz $R/s31_aboard_trial.npz"
fit1() {  # <name> <extra fit arguments...>
  name=$1; shift
  [ -f $N/$name.pt ] && return
  while pgrep -f "approach.ai.pupil fit" > /dev/null; do sleep 60; done
  log "fit $name begins"
  .venv/bin/python -m approach.ai.pupil fit --start runs/pupil/pupil_32_hard_hours.pt --epochs 4 --seed 0 "$@" --out $N/$name.tmp.pt > $N/$name.log 2>&1 && mv $N/$name.tmp.pt $N/$name.pt || { log "fit $name FAILED"; exit 1; }
  cp runs/pupil/pupil_32_hard_hours.teacher.json $N/$name.teacher.json
  log "fit $name done: $(tail -1 $N/$name.log | cut -c1-200)"
}
fit1 r2t --data $LES --tried $L/all_change.npz
fit1 r2c --data $LES $L/clean_change.npz --tried $L/all_change.npz
while pgrep -f round2_fit_seeds.sh > /dev/null; do sleep 60; done
for net in r2t r2c std_seed1 std_seed2; do
  [ -f $N/$net.pt ] || { log "screen: $net missing"; continue; }
  for c in "9505 0 1 2 3 4 5 6 7" "9505 8 9 10 11 12 13 14 15" "9705 0 1 2 3 4 5 6 7" "9705 8 9 10 11 12 13 14 15"; do
    bash $SC/round2_fly_net32.sh $net $N/$net.pt "$c" &
  done
  wait
  log "screen $net done: $(python3 -c "
import csv, glob
t = [0, 0, 0, 0, 0, 0.0]
for f in glob.glob('$SC/r2eval/$net/s*.csv'):
    r = list(csv.DictReader(open(f)))[0]
    t[0] += 1; t[1] += int(r['landed']); t[2] += int(r['separation_losses']) + int(r.get('losses_with_departures') or 0) + int(r.get('losses_with_others') or 0)
    t[3] += int(r['go_arounds']); t[4] += int(r['gaps_inside_minimum']); t[5] += float(r['minutes_per_arrival_all']) * int(r['arrivals'])
print('hours', t[0], 'landed', t[1], 'losses', t[2], 'go-arounds', t[3], 'pairs inside', t[4])")"
done
log "learn and screen done"
