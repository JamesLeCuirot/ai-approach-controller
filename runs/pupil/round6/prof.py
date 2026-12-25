# Where the time goes: a judging hour with the network alone (no look-ahead), profiled. ROOT: the code to run.
import os,sys,cProfile,pstats,time
sys.path.insert(0,os.environ["ROOT"]); os.chdir(os.environ["ROOT"]); os.environ["OMP_NUM_THREADS"]="1"
sys.path.insert(0,"/tmp/claude-0/s/673045013810/scratchpad/r3"); from common import *
for v in [k for k in os.environ if k.startswith("APPROACH_")]: os.environ.pop(v)
from approach.benchmark import safety_settings
from approach.ai import pupil as P
from approach.live.shadow import teacher_of
os.environ.update({**safety_settings(),**P.guide_settings()}); model=P.load_model(STD); s=dev_sessions(600,1)[int(sys.argv[1])]
def go(): return P.fly(model,[s],seed=int(sys.argv[1]),planner=teacher_of(STD),steady=P.STEADY,trying=0,level_margin_ft=300.0,world={"descents":"by_speed","slowing":"needed","pressed":"needed"},stack_order=True,departures=True,departure_control=True,departures_clear=True,others=True,from_handover=True,stall_guard_s=300.0,log=lambda *_:None)
pr=cProfile.Profile(); t=time.time(); pr.enable(); rows,_=go(); pr.disable(); print("seconds",round(time.time()-t,1),{k:rows[0].get(k) for k in ("landed","separation_losses","losses_with_others","minutes_per_arrival_all")})
pstats.Stats(pr).sort_stats("tottime").print_stats(16)
