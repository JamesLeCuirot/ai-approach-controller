#!/usr/bin/env bash
# Make a fresh Linux machine ready to fly sessions: a virtual environment with the CPU build of PyTorch, the
# requirements, VATSIM UK's sector file, and the winds for every hour of real traffic. Run from the repository's
# root after cloning it. The simulator and the network run on ordinary processor cores (no GPU is used), and every
# run is made of independent sessions, so the pace follows the number of cores: see "Running on a bigger machine"
# in the README.
#
#   git clone https://github.com/JamesLeCuirot/ai-approach-controller.git && cd ai-approach-controller
#   ./scripts/setup_machine.sh
set -euo pipefail

python3 -m venv .venv
.venv/bin/pip install --quiet --upgrade pip
.venv/bin/pip install --quiet torch --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install --quiet -r requirements.txt
./scripts/fetch_sector_file.sh
# Winds (NOAA GFS) for the hours of real traffic on the training, practice and test days: about 2,000 small files
# (75 MB), fetched once; allow an hour or two (about 500 took half an hour here).
.venv/bin/python -m approach.data.gfs --prefetch train train2 test
# A quick check that it flies: the tests of the simulated world and of the trained network.
.venv/bin/python -m pytest tests/test_world.py tests/test_pupil.py -q
echo "Ready: $(nproc) cores. Fly with .venv/bin/python -m approach.ai.pupil fly --model kept ... (see the README)"
