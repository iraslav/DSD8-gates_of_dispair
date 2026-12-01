# AI Activity Log — DSD-8 project
# Maintained from: 2026-12-01
# Scope: everything done by the AI agent about this project (research, files created, installs, GDS-II work, etc.)

================================================================================
Entry 001 — 2026-12-01
================================================================================
Action: Researched YouTube for similar project videos using browser control.
- Opened YouTube search, extracted ~15 video links (custom 8-bit/32-bit CPU in Verilog, NN/CNN accelerators on FPGA, student team presentations).
- Created file: VIDEO_REFERENCE_LINKS.md (curated links + 10-min/3-student structure).
- Closed all 14 browser tabs afterward to free memory.

Entry 002 — 2026-12-01
================================================================================
Action: Recorded video format guidelines.
- Created file: video_guidelines.txt
- Content: agreed format (PPT part-by-part, webcam PiP lower-left square/circular), ~10 min, self-explanatory rules, freehand/unique-touch ideas approved by teacher, 3-student ownership split, production checklist.

Entry 003 — 2026-12-01
================================================================================
Action: Yosys / GDS-II preparation (install check).
- Checked yosys: ALREADY INSTALLED at /home/hamadullah/.local/bin/yosys, version 0.71+52 (git sha1 e4a169b8f).
- Binary size: ~38 MB. No install needed.
- Checked companion tools for a full RTL->GDS flow:
    yosys      : INSTALLED (0.71+52)
    iverilog   : INSTALLED
    verilator  : INSTALLED
    gtkwave    : INSTALLED
    openlane   : NOT INSTALLED
    magic      : NOT INSTALLED
    klayout    : NOT INSTALLED
    netgen     : NOT INSTALLED
- Full RTL-to-GDS flow (OpenLane/LibreLane + sky130 PDK + magic/klayout) is HEAVY (several GB). NOT installed yet — awaiting user approval before proceeding.
- Notified user: yosys ready; heavy flow pending approval.

================================================================================
Pending / next steps
================================================================================
- [ ] User approval to install heavy RTL->GDS toolchain (OpenLane + sky130 PDK + magic + klayout).
- [ ] Once approved: install, then run synthesis (yosys) on rtl/ to produce netlist, then full flow to GDS-II.
- [ ] Log every subsequent action in this file.

Entry 004 — 2026-12-01 (GDS-II setup/check)
- Checked Nix: installed Nix 2.35.4 at /nix/var/nix/profiles/default/bin/nix.
- Cloned LibreLane source to /home/hamadullah/librelane.
- Downloaded pinned Nix LibreLane toolchain; Magic 8.3.623 and Yosys 0.62 are bundled.
- Ran LibreLane smoke test successfully through all 80 stages.
- Created gds/dsd8/config.json for dsd8_top.
- First DSD-8 run stopped because project path has spaces (Local Disk, Digital System Design); LibreLane/Yosys parsed the path incorrectly.
- No no-spaces worktree has been created yet; no rerun performed as of check.

Entry 005 — 2026-12-01 (GDS-II completion)
- Installed Nix 2.35.4; cloned LibreLane 3.0.17; LibreLane smoke-test passed 80/80.
- Ran a manual conda RTL->GDS attempt first; it hit version mismatch (Magic 8.3.462 vs 8.3.623) and space-in-path; switched to Nix LibreLane.
- Discovered harmless Nix warning: 'nixpkgs' not found in Nix search path; LibreLane "uses bash from your environment". Not a flow error.
- Discovered deprecated PL_TARGET_DENSITY -> renamed to PL_TARGET_DENSITY_PCT (35).
- Discovered synthesis-incompatible RTL in instr_memory.v: $value$plusargs("IMEM=%s") and $readmemh(variable). Patched no-spaces copy to $readmemh("cpu_test.hex", mem). Original repo rtl/instr_memory.v UNCHANGED (simulation uses plusargs). Synthesis patch saved at gds/dsd8/synth/instr_memory.v.
- Used no-spaces worktree /home/hamadullah/dsd8-gds to avoid paths-with-spaces bug.
- Fetched/enabled sky130A PDK (ciel 2fdf40d...); used --pdk sky130A (not --manual-pdk on empty dir).
- DSD-8 full RTL->GDS flow COMPLETED: Classic - Stage 80/80; Antenna PASSED; LVS PASSED; DRC PASSED.
- CLOCK_PERIOD=20ns, FP_CORE_UTIL=30, PL_TARGET_DENSITY_PCT=35.
- Final GDS copied into project: gds/dsd8/final_gds/dsd8_top.gds (19M), dsd8_top.magic.gds, dsd8_top.klayout.gds, metrics.json.
- Created reusable runner: scripts/run_gds.sh; config: gds/dsd8/config.json.
- Note: 'kill 61317' earlier failed because process 61317 had already exited. The 'Terminated' run was interrupted by user; re-run created a fresh run.

Entry 006 — 2026-12-01 (verification)
- Verified original repo RTL UNCHANGED (git diff rtl/ = 0). Original instr_memory.v keeps simulation-only $value$plusargs.
- `make all` passes: Verilator lint clean + 13/13 unit + 2/2 conformance.
- GDS-II metrics from final/metrics.json: magic__drc_error__count=0, klayout__drc_error__count=0, route__drc_errors=0, design__lvs_error__count=0, antenna__violating__nets=0; die area ~322,141 um^2; 62,944 instances.
