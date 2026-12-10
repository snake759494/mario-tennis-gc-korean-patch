#!/bin/bash
# usage: step.sh out.png "cmd" "cmd"...
out=$1; shift
python emu.py cmd "$@" && python emu.py shot "$out"
