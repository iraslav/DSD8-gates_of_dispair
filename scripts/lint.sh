#!/usr/bin/env bash
# lint.sh -- static checks on rtl/, using Verilator's lint-only mode.
#
# This is the first CI job (Section on the CI pipeline in the deck):
# it catches inferred latches, width mismatches and other synthesis
# hazards *before* anything is simulated. "No inferred latches" is a
# named criterion under Design quality in the mark allocation -- do
# not silence a real warning here, fix it.
set -euo pipefail

cd "$(dirname "$0")/.."

if ! command -v verilator >/dev/null 2>&1; then
    echo "verilator not found -- install it (apt-get install verilator, or see"
    echo "https://verilator.org/guide/latest/install.html) before running lint."
    exit 1
fi

# both board tops: dsd8_top (no UART pins) and dsd8_top_uart (full system)
echo "Linting rtl/*.v (top dsd8_top) with: verilator --lint-only -Wall"
verilator --lint-only -Wall --top-module dsd8_top rtl/*.v

echo "Linting rtl/*.v (top dsd8_top_uart) with: verilator --lint-only -Wall"
SRCS_ORIG=(); for f in rtl/*.v; do [ "$(basename "$f")" = "dsd8_top.v" ] || SRCS_ORIG+=("$f"); done
verilator --lint-only -Wall --top-module dsd8_top_uart "${SRCS_ORIG[@]}"
echo "lint: clean"
