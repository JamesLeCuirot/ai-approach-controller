#!/bin/bash
# the closed-runway and emergency extra losses of session 35, one change at a time
cd /tmp/claude-0/s/673045013810/scratchpad/s46
TAG=fh FH=--from-handover BOTTOM=0 bash fly_iso.sh closed 35
TAG=b FH= BOTTOM=1 bash fly_iso.sh closed 35
TAG=fh FH=--from-handover BOTTOM=0 bash fly_iso.sh emergency 35
TAG=b FH= BOTTOM=1 bash fly_iso.sh emergency 35
