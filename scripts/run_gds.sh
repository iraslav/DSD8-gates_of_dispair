#!/bin/bash
# RTL -> GDSII for DSD-8 via Nix + LibreLane (sky130A).
# Requires Nix + ~/librelane (nix-shell shell.nix). Runs in a no-spaces worktree.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK=/home/hamadullah/dsd8-gds
NIX="source /nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh"

# 1. no-spaces synthesis copy
rm -rf "$WORK"
mkdir -p "$WORK/gds/dsd8" "$WORK/rtl"
cp -a "$REPO_ROOT/rtl/." "$WORK/rtl/"
cp "$REPO_ROOT/tb/cpu_test.hex" "$WORK/rtl/cpu_test.hex"
# 2. synthesis-friendly instruction memory (no $value$plusargs; constant $readmemh)
cp "$REPO_ROOT/gds/dsd8/synth/instr_memory.v" "$WORK/rtl/instr_memory.v"
# 3. config
cp "$REPO_ROOT/gds/dsd8/config.json" "$WORK/gds/dsd8/config.json"

# 4. run LibreLane
cd "$WORK/gds/dsd8"
eval "$NIX"
nix-shell ~/librelane/shell.nix --run "librelane --log-level ERROR --pdk sky130A config.json"

echo "GDS output: $WORK/gds/dsd8/runs/\$LATEST/final/gds/dsd8_top.gds"
