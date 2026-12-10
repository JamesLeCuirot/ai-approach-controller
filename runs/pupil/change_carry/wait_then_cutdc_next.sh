#!/bin/bash
# Waits for the cutoff+climb-out arm on the eight busiest change hours to end, then flies it on the next eight.
cd /tmp/claude-0/s/673045013810/scratchpad
while pgrep -f "change-cutof[f] --departures-clear --part (6|17|35|28|10|20|7|24) " >/dev/null; do sleep 60; done
bash fly_carry4.sh cutdc:45 cutdc:21 cutdc:4 cutdc:46 &
bash fly_carry4.sh cutdc:38 cutdc:5 cutdc:2 cutdc:43 &
wait
