# DSD-8 Microprocessor | Gates of Despair

<p align="center"><b>An 8-bit Harvard-architecture processor with a signed INT8 neural-network accelerator</b><br>Digital System Design · Semester 7 · Sukkur IBA University</p>

<p align="center">
  <a href="https://hamadbijarani.github.io/projects/sem-7/dsd8-processor.html">Project website</a> ·
  <a href="https://www.youtube.com/watch?v=9fCVmxet57M">Project video</a> ·
  <a href="doc/schematics/DSD8_System_Schematic_A2.pdf">System schematic (PDF)</a> ·
  <a href="doc/schematics/DSD8_Gate_Level_Schematics.pdf">Gate-level schematics (PDF)</a> ·
  <a href="https://gitdiagram.com/iraslav/DSD8-gates_of_dispair">Repository map</a>
</p>

<p align="center">
  <img alt="Verilog-2005" src="https://img.shields.io/badge/HDL-Verilog--2005-blue">
  <a href="https://github.com/iraslav/DSD8-gates_of_dispair/actions"><img alt="CI status" src="https://github.com/iraslav/DSD8-gates_of_dispair/actions/workflows/ci.yml/badge.svg?branch=main"></a>
</p>

| Baseline architecture | Reported verification | Reported accelerator result |
| :--- | :--- | :--- |
| 8-bit datapath, 16-bit ISA, 512-word ROM, 256-byte RAM | 18/18 unit TBs; 24/24 local traces; 2,000 random programs | 22.7x Iris and 14.3x CNN cycle-count speedup compared with software shift-and-add |

> **Evidence scope:** this report describes the RTL, repository test plan, saved waveforms, and recorded project results. The 24 stored conformance programs are not the instructor's separate 40-program assessment suite. Cycle-count speedups are from simulation, not measured silicon speed, power or FPGA performance.

## Contents

1. [Introduction](#1-introduction)
2. [Team and delegation of tasks](#2-team-and-delegation-of-tasks)
3. [Project implementation Gantt chart](#3-project-implementation-gantt-chart)
4. [Tools used](#4-tools-used)
5. [System design requirements and ISA](#5-system-design-requirements)
6. [Additional part: neural-network accelerator](#6-introduction-to-our-additional-part)
7. [Process of development](#7-process-of-development)
8. [Module-by-module implementation and gradual integration](#8-module-by-module-implementation-and-gradual-integration)
9. [Clock-cycle execution and timing diagrams](#9-clock-cycle-execution-and-timing-diagrams)
10. [Reported bugs and their resolution](#10-reported-bugs-and-how-they-were-resolved)
11. [Testbench design strategy](#11-testbench-design-strategy)
12. [Performance on our testbenches](#12-performance-on-our-testbenches)
13. [Performance on other testbenches](#13-performance-on-other-testbenches)
14. [CPI, bottlenecks and design improvements](#14-performance-analysis)
15. [Key takeaways, challenges and lessons learned](#15-key-takeaways-and-reflection)
16. [Video, reproduction and references](#16-video-demonstration) · [Getting started](#getting-started) · [References](#references)

---

## 1. Introduction

**Can a processor with no multiplication instruction perform neural-network inference?** DSD-8 addresses this question by implementing a complete programmable processor from the frozen course specification, then attaching a purpose-built compute peripheral. The aim was not only to produce working RTL, but to verify the architecture and measure the effect of a hardware/software co-design decision.

The baseline is a multi-cycle, Harvard-architecture CPU: instructions and data occupy separate memories. It fetches an instruction, decodes its operands, executes the required operation, accesses memory or I/O if needed, and commits the result. The add-on accelerates signed multiply-accumulate (MAC) operations using the existing I/O interface without adding opcodes or changing the core's external interface.

[![Baseline DSD-8 and neural-network accelerator](doc/images/baseline_addon.png)](doc/images/baseline_addon.png)

*Figure 1. Baseline processor (blue) and our additional accelerator (orange). The standard IN/OUT handshake is the boundary between the two.*

| Component | Purpose |
| --- | --- |
| **Fetch** (`prog_counter`, `instr_memory`, `instr_decoder`) | The 9-bit program counter selects a 16-bit word from the instruction ROM; the instruction register stabilises it and the decoder extracts its fields. |
| **Datapath** (`register_file`, `alu`, `flags_reg`) | Eight general-purpose registers feed the ALU. A write-back multiplexer selects an ALU result, immediate, RAM value or I/O value; a flags register holds Z, N, C and V. |
| **Control and memory** (`control_unit`, `data_memory`, `io_bus`) | A six-state finite-state machine (FSM) asserts the appropriate enables. Data RAM handles loads/stores; the I/O bus connects board devices and peripherals. |
| **Integration** (`dsd8_cpu`, `dsd8_top`) | The CPU ties fetch, control and datapath together; the board top connects the CPU to ROM, I/O and external pins. |
| **Additional hardware** | The accelerator's port interface accepts activations and weights, performs signed MACs, requantises the accumulator and optionally applies a lookup-table activation. |

[![System schematic](doc/images/system_schematic.png)](doc/schematics/DSD8_System_Schematic_A2.pdf)

*Figure 2. Complete system schematic: U1 instruction ROM, U2 CPU, U3 I/O bus and U4 accelerator. Click to open the full-size schematic.*

**Project objectives**

- Implement the frozen programmer's model, eleven named modules and retirement interface in synthesizable Verilog-2005.
- Develop independently testable modules and integrate them without silently changing their contracts.
- Compare instruction-level architectural effects with a golden reference, and verify clock-level behaviour with unit TBs and waveforms.
- Implement a compatible INT8 inference accelerator and demonstrate correctness and measured cycle reductions.
- Document design decisions, failures, limitations, contributions and proposed improvements.

For a beginner-friendly walk through the processor and accelerator, see the [illustrated story in Appendix A](#appendix-a-the-dsd-8-story-the-little-machine-that-could-think). Detailed clickable schematics for the eleven modules appear in [Section 8](#8-module-by-module-implementation-and-gradual-integration).

---

## 2. Team and Delegation of Tasks

<table align="center">
<tr>
<td align="center" width="33%"><img src="doc/team/areeb.jpg" width="155" alt="Areeb Ur Rehman Memon"><br><b>Areeb Ur Rehman Memon</b><br>Member A · Fetch and top level</td>
<td align="center" width="33%"><img src="doc/team/hamadullah.jpg" width="155" alt="Hamadullah Bijarani"><br><b>Hamadullah Bijarani</b><br>Member B · Datapath and accelerator</td>
<td align="center" width="33%"><img src="doc/team/sarang.jpg" width="155" alt="Sarang Haider Khoso"><br><b>Sarang Haider Khoso</b><br>Member C · Memory, I/O and control</td>
</tr>
</table>

| Member | Assigned RTL / integration | Verification and deliverables | Examples from Git |
| --- | --- | --- | --- |
| **Areeb (A)** | `prog_counter`, `instr_memory`, `instr_decoder`; IR and `ir_pc` path; board tops | Fetch/decoder/ROM TBs, CPU and top-level tests; report; review fixes R1, R5, R7 | [PC](https://github.com/iraslav/DSD8-gates_of_dispair/commit/91b0433), [ROM](https://github.com/iraslav/DSD8-gates_of_dispair/commit/5c9baa0), [top level](https://github.com/iraslav/DSD8-gates_of_dispair/commit/484ac07), [PR #2](https://github.com/iraslav/DSD8-gates_of_dispair/pull/2) |
| **Hamadullah (B)** | `register_file`, `alu`, `flags_reg`; NN accelerator, seven-segment driver, board peripherals | ALU random tests; accelerator TBs; MLP/CNN programs, CI, build flow and project website; fixes R2/R3 | [Datapath](https://github.com/iraslav/DSD8-gates_of_dispair/commit/cb094d2), [accelerator and demos](https://github.com/iraslav/DSD8-gates_of_dispair/commit/f2ca74e), [CNN benchmark](https://github.com/iraslav/DSD8-gates_of_dispair/commit/2e92c06), [CI](https://github.com/iraslav/DSD8-gates_of_dispair/commit/e5de60d) |
| **Sarang (C)** | `data_memory`, `control_unit`, `io_bus`; CPU data-memory-valid and IN/OUT logic | RAM/control/bus TBs, reset/halt test, conformance programs; fixes R4/R6/R11 | [Memory](https://github.com/iraslav/DSD8-gates_of_dispair/commit/d5d9d89), [controller](https://github.com/iraslav/DSD8-gates_of_dispair/commit/1cb2491), [I/O](https://github.com/iraslav/DSD8-gates_of_dispair/commit/b62f7db), [PR #11](https://github.com/iraslav/DSD8-gates_of_dispair/pull/11) |
| **All members** | `dsd8_cpu`, system integration, interface agreement and review | Verification closure, documentation, schematics, demonstration and individual defence | [Pull requests](https://github.com/iraslav/DSD8-gates_of_dispair/pulls?q=is%3Apr), [commit history](https://github.com/iraslav/DSD8-gates_of_dispair/commits/main/) |

Source-file ownership comments specify responsibilities rather than asserting that every edit was made solely by one person. Integration was a shared task. The team used Git branches, pull requests and regression checks; the [pre-push hook](githooks/pre-push) is an additional local safeguard when installed.

---

## 3. Project Implementation Gantt Chart

The project ran across the course's weeks 11-16. The bars below are a development timeline reconstructed from the repository dates, not a claim that every task began on the displayed day. The specification defines M1-M6 as graded checkpoints.

```mermaid
gantt
    title DSD-8 development timeline
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    section Team
    Specification and repository setup :done, t1, 2026-10-19, 2026-10-26
    Core integration and demo programs :done, t2, 2026-11-02, 2026-11-17
    CI and regression refinement :done, t3, 2026-11-17, 2026-11-20
    Review, netlist and documentation :done, t4, 2026-11-20, 2026-12-13
    section A - Fetch
    Fetch and board-top implementation :done, a1, 2026-10-27, 2026-11-10
    section B - Datapath
    Datapath and unit tests :done, b1, 2026-10-27, 2026-11-10
    NN and CNN extension, benchmarks :done, b2, 2026-11-10, 2026-11-16
    section C - Control
    Memory, controller and I/O :done, c1, 2026-11-02, 2026-11-12
    section Follow-up
    Instructor feedback, Dec 1 and 3 :crit, f1, 2026-12-01, 2026-12-03
    GDS-II and revised documentation :done, f2, 2026-12-08, 2026-12-13
```

| Milestone | Course requirement | Evidence/status |
| --- | --- | --- |
| M1 (W11) | Ownership, architecture, control table, repository and CI plan | [Team](#2-team-and-delegation-of-tasks), [design](#5-system-design-requirements) and [CI](.github/workflows/ci.yml) |
| M2 (W12) | ALU, register file, decoder and constrained-random ALU TB | Implemented; [TBs](tb/) |
| M3 (W13) | Fetch, core integration, trace format; official T05, T01, T23 | Core demonstrated; official IDs not independently assessed here |
| M4 (W14) | First 30 official tests; bug log | Directed local tests and [bug log](doc/bug_log.md) exist; official 30-test result not documented |
| M5 (W15) | All 40 official tests, verification report, partner review | 24/24 local traces reported; official and partner-team results not provided |
| M6 (W16) | Repository, report, demonstration, individual defence | Repository, report and video link present; grading/defence results not claimed |

---

## 4. Tools Used

| Tool | Role in the workflow |
| --- | --- |
| **ModelSim / Questa** | GUI HDL simulation, stepping clock cycles, observing FSM state and investigating control/retire timing. |
| **Visual Studio Code** | Verilog, Python and assembly editing; integrated terminal and Git diff review. |
| **EDA Playground** | Browser-based isolated HDL experiments, such as checking carry/borrow logic and minimal testbenches. |
| **Icarus Verilog (iverilog + vvp)** | Compiles/runs the scripted Verilog-2005 unit tests, whole-program tests and accelerator demos. |
| **GTKWave** | Opens VCD dumps to inspect clocks, buses, flags, handshakes and MAC pipeline stages. |
| **Verilator** | Static `-Wall` lint for widths, unused logic and unintended latches. |
| **Yosys + Graphviz** | RTL synthesis, structural statistics, netlist and logic diagrams. |
| **LibreLane / Sky130A / KLayout** | Recorded RTL-to-GDS-II flow and physical-layout viewing; see [the flow guide](GDS-II_GUIDE.md). |
| **Python, GNU Make, Git and GitHub Actions** | Assembly, reference modelling, benchmark generation, automated trace comparison, version control and regression checks. |

The repository's reproducible automated flow uses Icarus, Verilator, Python and Make; ModelSim and EDA Playground are supplementary interactive tools. See [Getting started](#getting-started) for commands and [References](#references) for documentation.

---

## 5. System Design Requirements

The specification fixes the **ISA (instruction set architecture)**, programmer's model, interfaces and architectural outcomes. Teams may choose the internal implementation. Our design separates the architecture visible to software from the microarchitecture deciding which signals change in each cycle.

| Requirement | DSD-8 implementation |
| --- | --- |
| R1-R3 | 8-bit datapath; R0-R7, all writable; four flags Z, N, C, V |
| R4-R5 | 512 x 16-bit instruction ROM (1,024 bytes); separate 256 x 8-bit data RAM |
| R6-R7 | Active-low synchronous reset; at least two edges; PC, registers and flags reset, and all DMEM reads zero until written |
| R8-R9 | HLT results in permanent halt until reset; PC held on HLT, no more retire pulses |
| R11, R19-R21 | 256 I/O port addresses; `io_rd` or `io_wr` with `io_ready` handshake; unmapped reads zero, writes ignored |
| R12-R13, R22-R23 | Frozen core/module interfaces; one correctly formatted retirement event per instruction |
| R24-R25 | Self-checking module tests; at least 10,000 constrained-random ALU pairs and reported corner coverage |

### Instruction set: how to read the 16-bit word

[![Five formats showing bit positions and operands](doc/images/instruction_formats.png)](doc/images/instruction_formats.png)

*Figure 3. Instruction encodings. Every opcode occupies IR[15:12]. Register numbers are three bits; register values are eight bits.*

| Format | Fields, MSB → LSB | Example (hex → instruction) | Interpretation |
| --- | --- | --- | --- |
| R | opcode[15:12], rd[11:9], rs1[8:6], rs2[5:3], reserved[2:0] | `4650` → `ADD R3,R1,R2` | R3 ← R1 + R2; write flags. SHL/SHR ignore rs2; CMP writes no register. |
| I | opcode, rd, reserved bit 8, imm8[7:0] | `1205` → `LDI R1,5` | R1 ← 5; no flags change. |
| M | opcode, rd/data register, rs1/address register, reserved[5:0] | `3700` → `ST [R4],R3` | Memory at R4 ← R3. For LD, the first field names the destination. |
| J | opcode, cond[11:9], addr9[8:0] | `D006` → `BEQ 0x006` | Absolute target loaded when Z=1. JMP has reserved condition bits. |
| P | opcode, register[11:9], dir[8], port[7:0] | `EB40` → `OUT 0x40,R5` | dir=1 sends R5; dir=0 reads into destination; both wait for ready. |
| Opcode-only | remaining bits zero | `0000`, `F000` | NOP and HLT. |

**Notation:** `R[x]` is the byte stored in register x; `DMEM[a]` is the byte at address a; `←` means assignment at the appropriate clock edge. `0x` prefixes hex; `[hi:lo]` selects bits. `imm8` is an unsigned bit field (negative INT8 constants are encoded as two's-complement bytes); `addr9` is a 9-bit word address. Reserved bits are zero. The four flags are Z (zero), N (result bit 7), C (carry/no borrow), and V (signed overflow).

### ISA and the datapath for each instruction

In the following table, every instruction begins by fetching the word at PC into IR and saving that address in `ir_pc`. The PC normally increments modulo 512. The state-specific changes below describe what happens after fetch; the complete state path and enable table are in [Section 7](#7-process-of-development).

| Opcode | Assembly | Data flow and architectural effect | Flags |
| :---: | --- | --- | --- |
| 0 | `NOP` | No data-path write; next instruction | Unchanged |
| 1 | `LDI Rd, imm8` | Decoder immediate → WB mux → R[rd] | Unchanged |
| 2 | `LD Rd, [Ra]` | R[ra] → RAM address; RAM output → WB mux → R[rd] | Unchanged |
| 3 | `ST [Ra], Rb` | R[ra] → RAM address; R[rb] → RAM data; `mem_we` | Unchanged |
| 4 | `ADD Rd, Ra, Rb` | Two register reads → 9-bit addition; low 8 bits → R[rd] | Z,N,C,V |
| 5 | `SUB Rd, Ra, Rb` | R[ra] + ~R[rb] + 1 → R[rd] | Z,N,C,V |
| 6 | `AND Rd, Ra, Rb` | Bitwise AND → R[rd] | Z,N; C=V=0 |
| 7 | `OR Rd, Ra, Rb` | Bitwise OR → R[rd] | Z,N; C=V=0 |
| 8 | `XOR Rd, Ra, Rb` | Bitwise XOR → R[rd] | Z,N; C=V=0 |
| 9 | `SHL Rd, Ra` | Logical left shift; 0 fills bit 0 → R[rd] | Z,N; C=old bit 7; V=0 |
| A | `SHR Rd, Ra` | Logical right shift; 0 fills bit 7 → R[rd] | Z,N; C=old bit 0; V=0 |
| B | `CMP Ra,Rb` | ALU subtracts; only flags register writes, no RF write | Z,N,C,V |
| C | `JMP addr9` | Decoder target → PC input; `pc_load=1` | Unchanged |
| D | `Bcc addr9` | Control selects flag; target → PC only if condition true | Unchanged |
| E | `IN Rd,port` / `OUT port,Rb` | IN: port → `io_rdata` → WB → Rd. OUT: Rb → `io_wdata` → port. Commit on ready. | Unchanged |
| F | `HLT` | Reload `ir_pc` into PC and enter HALTED; retire once | Unchanged |

Branch condition encoding: EQ=0 (Z), NE=1 (!Z), CS=2 (C), CC=3 (!C), MI=4 (N), PL=5 (!N), VS=6 (V), VC=7 (!V). For SUB and CMP, **C=1 means no unsigned borrow**, i.e. A ≥ B. Signed less-than is N XOR V, not carry alone. MOV and NOT are assembler pseudo-operations, not separate opcodes: MOV becomes OR of one register with itself, NOT uses XOR against a register containing FF. Both affect flags.

### Standard I/O ports

| Port | Direction | Function |
| --- | --- | --- |
| 0x00 / 0x01 | R | Switches / buttons |
| 0x02 | W | LEDs |
| 0x10 / 0x11 | W | Seven-segment display value / digit enable |
| 0x20 / 0x21 / 0x22 | W / R / R | UART TX / RX / status |
| 0x30 / 0x31 | R / W | Timer count / control |
| 0x40 | R/W | SLOW_ECHO, variable ready latency |
| 0x50-0x5F | R/W as defined | Additional NN peripheral, initially locked |

[![Input paths](doc/images/input_paths.png)](doc/images/input_paths.png)

*Figure 4. Program data is loaded through the instruction ROM image; runtime input enters through the I/O bus. There is no shared instruction/data memory.*

---

## 6. Introduction to Our Additional Part

The baseline ALU has no multiply instruction. A multiply implemented as repeated addition or shift-and-add takes many fetched instructions, so neural-network dot products incur a high instruction count. Our additional part is a **signed INT8 MAC peripheral** with a 24-bit wrapping accumulator, zero skipping, saturating requantisation and activation lookup tables. The trained model is evaluated in integer arithmetic; training is not done on the processor.

```mermaid
flowchart LR
    CPU["DSD-8 CPU<br/>IN / OUT"] <-->|"port, data, ready"| BUS["I/O bus<br/>0x50-0x5F"]
    BUS --> KEY["Lock / port logic"]
    KEY --> A["A register<br/>port 0x50"]
    KEY --> W["Weight write<br/>port 0x51"]
    A --> Z{"A or W = 0?"}
    W --> Z
    Z -->|yes| SK["Skip counter"]
    Z -->|no| S1["Stage 1<br/>Latch operands"]
    Z -->|no| MC["MAC counter<br/>accepted pair"]
    S1 --> S2["Stage 2<br/>Signed 16-bit product"]
    S2 --> S3["Stage 3<br/>24-bit accumulator"]
    S3 --> Q["Shift + sat8"]
    Q --> LUT["Activation LUT"]
    S3 --> B["Result / status<br/>read mux"]
    Q --> B
    LUT --> B
    B --> BUS
```

*Figure 5. Accelerator datapath from the implemented RTL. Counters increment at acceptance of a weight write, not at pipeline completion. The baseline instruction decoder is unchanged.*

[View the original accelerator schematic](doc/images/nn_accelerator.png) · [Synthesized MAC datapath](doc/images/yosys_nn_mac_pipe.png) · [RTL](rtl/nn_accel.v)

### Port interface and execution

| Port | Register | Behaviour |
| --- | --- | --- |
| 0x50 | NN_A | Write activation (signed byte) |
| 0x51 | NN_W | Write weight and start a non-zero MAC; a zero pair increments skip count |
| 0x52 | NN_CTRL | Bit 0 clears accumulator, bit 1 clears counters; waits for pipeline drain |
| 0x53-0x55 | NN_ACC0-2 | Read low, middle, high accumulator bytes; wait for pipeline drain |
| 0x56 / 0x57 | NN_SHIFT / NN_QOUT | Write shift 0-15 / read saturated signed byte |
| 0x58 / 0x59 | NN_LUT_SEL / NN_ACT | Select activation bank / read activation result |
| 0x5A / 0x5B | NN_LUT_IDX / NN_LUT_VAL | Direct table lookup index / value |
| 0x5C / 0x5D | NN_SKIPCNT / NN_MACCNT | Read saturating 8-bit counts of skipped / accepted nonzero pairs |
| 0x5E | Reserved | No defined operation |
| 0x5F | NN_KEY | Write A5 to unlock, any other byte locks; unlocked read shows busy and unlock status |

The pipeline accepts one pair at rising edge k, computes the 16-bit signed product at k+1, and adds its sign-extended value to the 24-bit accumulator at k+2. `busy = v1 | v2 | v3` remains high until the valid stages drain at k+3. A new nonzero pair may be accepted each cycle internally in posted mode, but **CPU instructions and the byte-wide bus limit sustained delivery**. In blocking mode a nonzero weight write waits while busy; in posted mode it can be accepted while busy. Result reads and accumulator clear wait for drainage; status/counter/lookup reads need not wait.

| Edge | Accepted pair | v1 v2 v3 after edge | Product | Accumulator |
| --- | --- | :---: | ---: | ---: |
| k | (3, 4) | 100 | old (0) | 0 |
| k+1 | none | 010 | 12 | 0 |
| k+2 | none | 001 | 12 | 12 |
| k+3 | none | 000 | 12 | 12; ready for dependent read |

For activation, `q = sat8(signed(acc) >>> shift)` clamps to [-128,127]. Four 256-entry ROM banks implement ReLU, scaled sigmoid, offset-binary identity and tanh. The raw accumulator wraps on overflow; unlike the saturating byte output, it does not automatically prevent arithmetic overflow.

### A complete simple example (3 × 4 = 12)

The following program is [sim/waveform_demo.asm](sim/waveform_demo.asm), with comments shortened. It uses only ordinary DSD-8 instructions.

```asm
LDI R0, 0xA5
OUT 0x5F, R0     ; unlock
LDI R0, 0x03
OUT 0x52, R0     ; clear accumulator and counters
LDI R1, 3
OUT 0x50, R1     ; activation
LDI R2, 4
OUT 0x51, R2     ; accept weight, start MAC
IN  R3, 0x53     ; low byte of result = 0x0C
OUT 0x02, R3     ; LEDs = 12
HLT
```

[![GTKWave showing exact MAC and LED signals](doc/images/gtkwave_nn.png)](doc/images/gtkwave_nn.png)

*Figure 6. Recorded accelerator waveform: unlock rises, MAC starts, busy and pipe-valid advance, product becomes 000C, accumulator becomes 00000C and LEDs become 0C. In this example the intervening IN fetch/decode/execute lets busy clear before its MEM_IO phase; a dependent request that arrives earlier would wait.*

### From one MAC to an actual neural network

A neuron computes a dot product plus bias, then an activation. The trained weights are quantised offline; bias is represented as an extra constant input in the benchmark. For each neuron the CPU clears the accelerator, sends input/weight pairs, then reads the shifted or activated result. This process repeats across layers.

| Workload | Topology | Storage constraint and solution |
| --- | --- | --- |
| Iris MLP | 4 inputs → 6 hidden → 3 outputs. 51 coefficient bytes including folded biases. | The generated program contains the inputs/coefficients as immediate constants. Looped variants initialise DMEM: W1 at 0-29, W2 at 32-52, hidden at 64-70, logits at 72-74, inputs at 80-84 and software scratch at 96-101. The unrolled a4 keeps weights as immediates instead. |
| Four-class MNIST CNN | 8×8 image → 4 valid 3×3 kernels → ReLU → 2×2 max pool → 36 features → 4 outputs. 188 coefficient bytes including biases. | The simulation-only stream supplies 64 image bytes and 188 coefficients per sample through ports 0x44-0x46. Image and 40 conv coefficients are stored in DMEM; row buffers and pooled values fit; 148 FC coefficients are consumed directly from the stream. |

The accelerator is **not a model-weight memory**. The Iris demo embeds a small fixed model and sample in generated ROM images and executes within the existing memory budget. It does not require an external coefficient stream, but changing a statically embedded sample/model means regenerating the program. The CNN uses [sim/cnn_periph.v](sim/cnn_periph.v), which is not in the synthesizable board top; the CNN is therefore a valid simulation workload but not a standalone board demonstration. A larger board-ready network requires a real coefficient source, e.g. weight ROM or external flash accessed via I/O.

---

## 7. Process of Development

We chose a **multi-cycle control unit** rather than a single-cycle or pipelined baseline CPU, because explicit stages simplify enable timing, verification and the retirement contract. This trades instruction throughput for integration simplicity. It does not by itself establish a measured clock-frequency advantage.

[![Block diagram with wiring between modules](doc/images/block_diagram.png)](doc/images/block_diagram.png)

*Figure 7. CPU datapath. The decoder extracts register numbers and constants, the RF drives the ALU/RAM/I/O, and the write-back mux feeds the register file.*

[![FSM](doc/images/control_fsm.png)](doc/images/control_fsm.png)

*Figure 8. Six-state FSM. Red transitions correspond to retire events; MEM_IO can loop until the responding device is ready.*

**Control-signal table (implemented).** F = FETCH; D = DECODE; E = EXECUTE; M = MEM_IO; W = WRITEBACK. The state letter under an enable means it asserts in that state; “0” means deasserted. `wb_sel`: 00 ALU, 01 DMEM, 10 immediate, 11 I/O. F increments PC for every instruction; branch/HLT PC reload is separate. An instruction takes one clock per listed state, plus any MEM_IO wait cycles.

| Instruction | States | rf_we | mem_we | flags_we | wb_sel | PC reload | Retire | Cycles |
| --- | --- | --- | --- | --- | --- | --- | --- | ---: |
| NOP | F D | 0 | 0 | 0 | - | no | D | 2 |
| HLT | F D → H | 0 | 0 | 0 | - | D, own address | D | 2 |
| LDI | F D E W | W | 0 | 0 | 10 | no | W | 4 |
| ADD/SUB/AND/OR/XOR/SHL/SHR | F D E W | W | 0 | E | 00 | no | W | 4 |
| CMP | F D E | 0 | 0 | E | - | no | E | 3 |
| JMP | F D E | 0 | 0 | 0 | - | E | E | 3 |
| Bcc | F D E | 0 | 0 | 0 | - | E if true | E | 3 |
| LD | F D E M W | W | 0 | 0 | 01 | no | W | 5 |
| ST | F D E M | 0 | M | 0 | - | no | M | 4 |
| IN | F D E M* | M, ready | 0 | 0 | 11 | no | M, ready | 4 + wait |
| OUT | F D E M* | 0 | 0 | 0 | - | no | M, ready | 4 + wait |

During M*, the selected `io_rd` or `io_wr` stays active, the port/data remain stable, and no instruction retires until ready. H is the terminal state, not an additional instruction cycle.

### Design decision record

| Decision | Alternative considered | Rationale and trade-off |
| --- | --- | --- |
| D1: multi-cycle FSM | Single-cycle or pipeline | Separate state enables are easier to verify; incurs 2-5 cycles before I/O wait. |
| D2: IR + ir_pc | Decode the live ROM | Keeps instruction and original PC stable during execution; requires extra registers. |
| D3: retire-flags bypass | Use flags_reg output directly | CMP commits flags at its retire edge, so the old flags would otherwise appear in trace. |
| D4: select RF read port 2 | Add a third RF read port | Reuses read path for ST/OUT; extra mux instead of extra read network. |
| D5: direction selection in CPU | Add `io_dir` to controller | Maintains frozen controller ports; masks OUT register-write signal. |
| D6: ready gated by request | Permanently high ready for idle/fast devices | Preserves bus protocol. |
| D7: locked peripheral | New opcode or always-on peripheral | Keeps standard instruction semantics and unused extended ports inert after reset. |
| D8: 256-bit DMEM valid vector | Add reset to frozen RAM interface | Makes unwritten addresses appear zero after every reset without changing RAM ports; costs one validity bit per byte. |
| D9: HLT reload own address | Leave PC at next word | Fetched PC has already advanced; reload ensures visible PC points to HLT. |

---

## 8. Module-by-Module Implementation and Gradual Integration

Each module below has an RTL file, owner, testbench and purpose. Click a schematic group to examine the gate-level interconnections; the individual module rows are the functional guide. The board schematic groups related modules rather than inventing a separate circuit drawing for each.

| Frozen module | Owner | Implementation and interconnection | Self-checking test |
| --- | :---: | --- | --- |
| [prog_counter](rtl/prog_counter.v) | A | 9-bit PC; increment / load branch address | [TB](tb/tb_prog_counter.v) |
| [instr_memory](rtl/instr_memory.v) | A | 512×16 ROM; PC address → instruction word | [TB](tb/tb_instr_memory.v) |
| [instr_decoder](rtl/instr_decoder.v) | A | Slices opcode, register, immediate, branch and port fields from IR | [TB](tb/tb_instr_decoder.v) |
| [register_file](rtl/register_file.v) | B | 8×8 storage with two combinational reads and one synchronous write | [TB](tb/tb_register_file.v) |
| [alu](rtl/alu.v) | B | 9-bit ADD/SUB, logic, one-bit shifts, CMP flags | [TB](tb/tb_alu.v) |
| [flags_reg](rtl/flags_reg.v) | B | Four flags; controller's flags_we determines when stored | [TB](tb/tb_flags_reg.v) |
| [data_memory](rtl/data_memory.v) | C | 256×8 array; RF address + store value, synchronous write, combinational read | [TB](tb/tb_data_memory.v) |
| [control_unit](rtl/control_unit.v) | C | Opcode/flags/ready → FSM state, enables, branch decision and retire | [TB](tb/tb_control_unit.v) |
| [io_bus](rtl/io_bus.v) | C | Routes port accesses and returns data/ready from selected peripheral | [TB](tb/tb_io_bus.v) |
| [dsd8_cpu](rtl/dsd8_cpu.v) | A/B/C | Instantiates datapath/control; IR, PC, WB mux, DMEM validity, I/O direction and trace glue | [TB](tb/tb_cpu.v), [reset/halt](tb/tb_reset_halt.v) |
| [dsd8_top](rtl/dsd8_top.v) | A / team | Connects ROM, CPU, I/O bus and board pins; UART wrapper also available | [TB](tb/tb_dsd8_top.v) |

Additional modules: [nn_accel](rtl/nn_accel.v), [nn_mac_pipe](rtl/nn_mac_pipe.v), [nn_act](rtl/nn_act.v), [nn_lut_rom](rtl/nn_lut_rom.v), [seg7_driver](rtl/seg7_driver.v), [board_peripherals](rtl/board_peripherals.v), and [dsd8_top_uart](rtl/dsd8_top_uart.v).

<details>
<summary><b>System top level</b> (<code>dsd8_top</code>): ROM, CPU, I/O bus, accelerator and board pins (sheet 1)</summary>

[![Sheet 1, system top level](doc/images/modules/sheet1_system.png)](doc/images/modules/sheet1_system.png)

The board top connects the instruction ROM to the CPU's fetch port and the CPU's I/O bus to `io_bus`, which fans out to the switches, buttons, LEDs, the 7-segment driver, the peripherals and the accelerator.
</details>

<details>
<summary><b>CPU datapath</b> (<code>dsd8_cpu</code>): how the modules are wired, write-back mux, IN/OUT qualification (sheet 2)</summary>

[![Sheet 2, CPU datapath](doc/images/modules/sheet2_cpu_datapath.png)](doc/images/modules/sheet2_cpu_datapath.png)

`dsd8_cpu` holds the IR and `ir_pc`, chooses what is written back to the register file (`wb_sel`: ALU, data memory, immediate or I/O), and turns the control unit's generic I/O request into `io_rd` or `io_wr` using the instruction's direction bit.
</details>

<details>
<summary><b>Fetch</b> (<code>prog_counter</code>, IR, <code>ir_pc</code>): owner A (sheet 3)</summary>

[![Sheet 3, program counter and instruction register](doc/images/modules/sheet3_pc_ir.png)](doc/images/modules/sheet3_pc_ir.png)

The 9-bit PC either counts up by one or loads `branch_addr`. The IR and `ir_pc` load only on a sequential fetch (`pc_en & ~pc_load`), so the decoder always sees a stable instruction and the trace reports the right address.
</details>

<details>
<summary><b>ALU</b> (<code>alu</code>): owner B (sheet 4)</summary>

[![Sheet 4, ALU](doc/images/modules/sheet4_alu.png)](doc/images/modules/sheet4_alu.png)

A 9-bit adder does ADD and SUB (SUB adds the inverted operand plus one, so C = 1 means no borrow). V comes from the operand and result sign bits; shifts put the bit that falls out into C. 265 gates, no flip-flops.
</details>

<details>
<summary><b>Register file and flags</b> (<code>register_file</code>, <code>flags_reg</code>): owner B (sheet 5)</summary>

[![Sheet 5, register file and flags](doc/images/modules/sheet5_regfile_flags.png)](doc/images/modules/sheet5_regfile_flags.png)

Eight 8-bit registers with one synchronous write port and two combinational read ports; the 4-bit flags register (Z N C V) is written only when `flags_we` is high.
</details>

<details>
<summary><b>Control unit</b> (<code>control_unit</code>): owner C (sheet 6)</summary>

[![Sheet 6, control unit](doc/images/modules/sheet6_control_unit.png)](doc/images/modules/sheet6_control_unit.png)

A six-state FSM (the structural netlist uses 3 state flip-flops). The opcode decides which states an instruction visits; MEM_IO repeats while `io_ready` is low; the branch condition is one of eight AND terms on the flags. 153 gates.
</details>

<details>
<summary><b>I/O bus and data memory</b> (<code>io_bus</code>, <code>data_memory</code> valid bits): owner C (sheet 7)</summary>

[![Sheet 7, I/O bus and data-memory valid array](doc/images/modules/sheet7_io_bus_dmem.png)](doc/images/modules/sheet7_io_bus_dmem.png)

`io_bus` decodes the port number: local registers (switches, buttons, LEDs, 7-segment), the accelerator range `0x50`-`0x5F`, and everything else forwarded to the peripherals. It returns `io_ready` only while a request is active. The 256 valid bits make unwritten data-memory bytes read as `0x00` after every reset.
</details>

<details>
<summary><b>NN accelerator</b> (<code>nn_accel</code>, <code>nn_mac_pipe</code>, <code>nn_act</code>, <code>nn_lut_rom</code>): owner B (sheet 8)</summary>

[![Sheet 8, NN accelerator](doc/images/modules/sheet8_nn_accel.png)](doc/images/modules/sheet8_nn_accel.png)

The add-on: port decode and lock, the three-stage MAC pipeline with zero-skip, requantisation and the activation look-up tables. Described in detail in the accelerator section.
</details>

**Gradual integration:** prove one route before the next. NOP/HLT proved PC and retirement; LDI added immediate/writeback; JMP enabled the PC reload path; ALU/CMP added operand/flag logic; LD/ST added the RAM path; IN/OUT added ready stalls; full programs and the additional accelerator then exercised combinations.

[![Test and integration flow](doc/images/verification_flow.png)](doc/images/verification_flow.png)

*Figure 9. Bring-up and verification flow. After a fix, rerun the earlier passing tests before adding a new path.*

### Baseline structural netlist and synthesis

The repository contains a [structural gate-level baseline](gate_level/) with the same functional ports as its RTL counterparts. ROM, RAM and accelerator are retained as macros; the CPU logic uses basic gates and D flip-flops. Different abstraction levels must not be mixed when comparing counts.

| Structural block | Gates | Flip-flops |
| --- | ---: | ---: |
| ALU | 265 | 0 |
| Control unit | 153 | 3 |
| Program counter | 98 | 9 |
| Register file | 795 | 64 |
| Flags register | 20 | 4 |
| I/O bus without accelerator | 224 | 24 |
| Whole CPU (reported structural netlist) | 5,238 | 361 |

[![Gate-level ALU logic](doc/images/gate_level_alu.png)](doc/schematics/DSD8_Gate_Level_Schematics.pdf)

*Figure 10. Sheet 4 of the structural schematic. The complete baseline netlist and equivalence scripts are in gate_level/.*

Previous Yosys generic synthesis reported 7,551 cells for the baseline `dsd8_cpu` including RAM (2,415 FFs, of which 2,048 are data bits), 104 cells for the bus without NN, and 1,979 cells for the accelerator (98 FFs). These counts are specific to the recorded synthesis setup and differ from the macro-based handcrafted netlist. The [full top-level synthesis script](gds/dsd8/yosys/synth_dsd8.ys), [log](gds/dsd8/yosys/yosys_synth.log), [statistics](gds/dsd8/yosys/synth_stat.txt), and [generated Verilog netlist](gds/dsd8/yosys/dsd8_top_synth.v) are available. The project's Yosys checks report no inferred latches. The separately saved flattened full-top synthesis statistics contain 6,269 generic cells; they are not directly additive with the older per-block estimates.

[![MAC datapath from Yosys show](doc/images/yosys_nn_mac_pipe.png)](doc/images/yosys_nn_mac_pipe.png)

*Figure 11. Synthesized MAC logic showing operands, multipliers, product and accumulator registers and the valid stages.*

[![DSD-8 chip layout](doc/images/gds_chip.png)](gds/dsd8/final_gds/dsd8_top.gds)

*Figure 12. Historical Sky130A GDS-II layout. See the [GDS-II guide](GDS-II_GUIDE.md), [GDS file](gds/dsd8/final_gds/dsd8_top.gds) and [metrics](gds/dsd8/final_gds/metrics.json).*

The saved LibreLane run reports zero routing/DRC errors, zero LVS errors and zero violating antenna nets. **It does not establish timing closure.** The [configuration](gds/dsd8/config.json) targets 20 ns, while [metrics.json](gds/dsd8/final_gds/metrics.json) records worst setup slack of -4.16 ns and 121 setup violations. The recorded die area is 322,141 µm² (about 0.322 mm²). The layout is historical; the previous report indicates its 2 December run predates the reviewed RTL revision. Regenerate using `scripts/run_gds.sh`, recheck all corners and close setup timing before claiming signoff. No fabricated chip, board-measured clock speed, power or FPGA Fmax is claimed.

---

## 9. Clock-Cycle Execution and Timing Diagrams

The original waveform plots and animation were generated by [scripts/make_figures.py](scripts/make_figures.py) from a simulated VCD of [sim/timing_demo.asm](sim/timing_demo.asm) and [sim/tb_timing.v](sim/tb_timing.v). In the recorded trace, **13 instructions retire in 61 cycles**, followed by the halted state. That is 4.69 cycles per instruction including SLOW_ECHO wait cycles.

[![Animated DSD-8 data flow, one clock cycle per frame](doc/images/cpu_animation.gif)](doc/images/cpu_animation.gif)

*Figure 13. Clock-cycle animation from the recorded RTL run. Highlighted blocks are active; red outline marks retirement.*

[![Complete recorded clock waveform](doc/images/wave_overview.png)](doc/images/wave_overview.png)

*Figure 14. Full-size execution waveform (click to zoom). The state strip marks FETCH/DECODE/EXECUTE/MEM_IO/WRITEBACK/HALTED. The last two columns show halted cycles after the 61st cycle; they are not counted in the CPI.*

**Reading the waveforms:** each column is a clock period ending at a rising edge; a high write enable triggers its state update at that edge. PC is the fetch pointer and can already point to the next word while IR/ir_pc still identify the current one. A red retire pulse marks that instruction's completion; no pulse occurs during a wait or after halt. Values shown in hex are bus/register values, not state numbers.

The following compact cycle table makes the wide overview legible on a small screen.

| Cycles | PC and encoded word | Instruction | States | Result at instruction retirement |
| --- | --- | --- | --- | --- |
| 1-4 | 000 : 1205 | LDI R1,5 | F D E W | R1=05 |
| 5-8 | 001 : 1405 | LDI R2,5 | F D E W | R2=05 |
| 9-12 | 002 : 4650 | ADD R3,R1,R2 | F D E W | R3=0A, flags 0000 |
| 13-15 | 003 : B050 | CMP R1,R2 | F D E | flags 1010 (Z=1,C=1) |
| 16-18 | 004 : D006 | BEQ 006 | F D E | PC=006; skips word 005 |
| 19-21 | 006 : D206 | BNE 006 | F D E | not taken; PC=007 |
| 22-25 | 007 : 1820 | LDI R4,20h | F D E W | R4=20 |
| 26-29 | 008 : 3700 | ST [R4],R3 | F D E M | DMEM[20]=0A |
| 30-34 | 009 : 2B00 | LD R5,[R4] | F D E M W | R5=0A |
| 35-44 | 00A : EB40 | OUT 40h,R5 | F D E M×7 | echo accepts 0A, 6 extra wait cycles |
| 45-56 | 00B : EC40 | IN R6,40h | F D E M×9 | R6=0A, 8 extra wait cycles |
| 57-59 | 00C : C00E | JMP 00E | F D E | PC=00E, skips 00D |
| 60-61 | 00E : F000 | HLT | F D → H | halted, PC=00E |

The timing bench's SLOW_ECHO delay register is sampled from a deterministic free-running counter (0-7); the request-setup cycle explains why the observed total extra wait may be eight cycles. The program has 47 base cycles plus 14 wait cycles.

### Register arithmetic: LDI, ADD and CMP

[![LDI, ADD and CMP timing](doc/images/wave_alu.png)](doc/images/wave_alu.png)

*Figure 15. Two immediate writes, an ADD and a flags-only CMP. The clock and enables indicate the exact edges of changes.*

At cycle 4, R1 receives 05; at cycle 8, R2 receives 05. After ADD's FETCH at cycle 9, the combinational ALU computes 0A; flags_we at cycle 11 commits 0000, and rf_we at cycle 12 commits R3=0A. CMP uses the difference 05−05=00: Z=1, N=0, C=1 (no borrow), V=0. It retires at cycle 15 with no RF write. The bypass ensures the trace carries the new flags at that edge.

<details>
<summary><b>Conditional branches: BEQ and BNE (Figure 16)</b></summary>

[![Taken and untaken branches](doc/images/wave_branch.png)](doc/images/wave_branch.png)

BEQ at PC 004 reads Z=1, asserts PC load and jumps to 006. BNE at 006 sees Z=1 and falls through to 007. Neither changes flags; branch decisions are visible in the next trace PC.
</details>

<details>
<summary><b>Memory operations: ST and LD (Figure 17)</b></summary>

[![Store and load timing](doc/images/wave_mem.png)](doc/images/wave_mem.png)

R4 is the address 20h and R3 carries 0Ah. ST asserts mem_we in M, writing DMEM[20h]. LD reaches W with wb_sel=01 and writes the read byte to R5; the preceding store data can be traced through the memory and RF writes.
</details>

<details>
<summary><b>I/O: OUT and IN with wait states (Figure 18)</b></summary>

[![SLOW_ECHO handshake](doc/images/wave_io.png)](doc/images/wave_io.png)

OUT holds port 40h, data and io_wr during six extra cycles; it retires once in the ready cycle. IN similarly waits eight extra cycles, then io_rd and ready are high and R6 writes 0Ah. No retirement or RF write occurs on the waiting cycles. This tests latency-independent execution.
</details>

<details>
<summary><b>JMP and HLT (Figure 19)</b></summary>

[![Jump and halt waveform](doc/images/wave_jmp.png)](doc/images/wave_jmp.png)

JMP loads 00Eh in E. HLT retires in D and reloads its own address; state becomes HALTED and no further architectural changes are retired.
</details>

<details>
<summary><b>Live board input (Figure 20)</b></summary>

[![Switches through IN and OUT](doc/images/wave_input.png)](doc/images/wave_input.png)

The program in [sim/input_demo.asm](sim/input_demo.asm) repeatedly reads switches and buttons, adds their values, and writes LEDs and the seven-segment display. Changing switches from 00 to 05 causes the next IN to load 05, ADD to compute the new sum and OUT to update LEDs. The testbench exercises actual runtime inputs without reassembling the program.
</details>

### GTKWave reproduction

[![GTKWave timing demo](doc/images/gtkwave_timing.png)](doc/images/gtkwave_timing.png)

*Figure 21. GTKWave view of the recorded baseline simulation. State encoding 0=F, 1=D, 2=E, 3=M, 4=W, 5=H.*

```bash
make figures
gtkwave build/figures/timing.vcd sim/dsd8_timing.gtkw
make waveform
gtkwave build/waveform/dsd8_wave.vcd sim/dsd8_wave.gtkw
```

---

## 10. Reported Bugs and How They Were Resolved

See the complete [bug log](doc/bug_log.md) and [review-fix record](doc/review_fixes.md). The latter uses R1-R11 as **review issue IDs**, distinct from the numbered requirements in the specification. The most useful examples demonstrate the symptom, the reason, the fix and the test that protects against regression.

| Example | Symptom / root cause | Fix and verification |
| --- | --- | --- |
| Idle I/O ready | `io_ready=1` without request violated requirement R20; found with protocol checker | Gate ready by read OR write; [I/O TB](tb/tb_io_bus.v), [CI fixes commit](https://github.com/iraslav/DSD8-gates_of_dispair/commit/e5de60d) |
| Review R1 (ROM synthesis) | Sim-only `$value$plusargs` in the synthesizable path | Guard with SYNTHESIS; fixed ROM image for hardware; [ROM TB](tb/tb_instr_memory.v), [synthesis log](gds/dsd8/yosys/yosys_synth.log) |
| Review R4 (reset) | A second program read stale RAM because RAM port has no reset | CPU valid vector reset to 0; read zero until written. [Reset/halt TB](tb/tb_reset_halt.v) |
| Review R5/R7 (PC/IR) | HLT exposed PC+1; jumps could capture irrelevant instruction words | Reload HLT address from ir_pc; IR only loads on sequential fetch (`pc_en && !pc_load`). [CPU TB](tb/tb_cpu.v) |
| Review R6 (frozen ports) | Controller gained non-spec `io_dir` | Qualify strobes in top-level CPU and mask OUT RF write; IN uses ready cycle. [Control TB](tb/tb_control_unit.v) |
| Review R2/R3 (board behaviour) | Flat segment bits; UART/timer/echo only in simulation | Hex driver and synthesisable board peripherals; [display TB](tb/tb_seg7_driver.v), [peripheral TB](tb/tb_board_peripherals.v) |
| Review R10/R11 (coverage) | Passing traces did not exercise board-level, repeated reset or all branch cases | Expanded tests, all 128 condition/flag combinations and waits. [Review commit](https://github.com/iraslav/DSD8-gates_of_dispair/commit/86ab1a1) |
| Benchmark argmax | Ties chose higher class; correct hardware trace still produced incorrect programmed output | Carry-aware comparison keeps lower class on tie; [CNN and benchmark commit](https://github.com/iraslav/DSD8-gates_of_dispair/commit/2e92c06) |
| Benchmark ROM overflow | Unrolled software baselines originally exceeded 512 words | Nested loops shrink Iris b0/b1 to 388/434 words; assert ROM capacity in generators. |
| Benchmark zero weight | Loop could underflow and execute 256 iterations | Zero guard; checked against integer reference. |

Other tracked defects include Windows path escaping in simulation scripts, test counter race conditions, lint warnings, and internal TB signal assumptions that prevented structural substitution. The review report records that all 24 local traces already matched **before** fixes, illustrating why passing conformance alone did not prove board-level or reset correctness.

---

## 11. Testbench Design Strategy

The test strategy proceeds from modules to whole programs to independent references. A trace comparison tests architectural results but not all implementation timing; unit tests also inspect the handshakes and cycle counts.

| Layer | Test method | Specific evidence |
| --- | --- | --- |
| 1. RTL lint and synthesis | Verilator and Yosys | Widths, unused logic, latches, synthesize both board tops |
| 2. Self-checking unit TBs | Directed vectors, boundary values and independent arithmetic reference | ALU: all 8 operations on 5×5 corner pairs (200 cases), then 10,000 constrained-random pairs. Control: 8×16 branch cases, stall, halt and per-class timing. |
| 3. System protocol and reset | Multi-instruction programs, repeat reset, board peripherals | No ready without request, no extra retirement, data RAM reads zero after reset, UART loopback and display behaviour |
| 4. Instruction-level conformance | Assembler → independent ISA model and RTL → trace diff | 24 stored programs including 2 specification examples |
| 5. Random programs | Reproducible seeds; constrained finite branches/loops | 2,000 recorded programs, 257,330 retired instructions; timer omitted from functional-model comparison because clock dependent |
| 6. Accelerator and structural verification | Signed random MAC tests, LUT checks, hardware/software output comparisons, gate-level substitution | MAC tests, entire LUT/shift/saturation cases, 230 Iris and 256 CNN system runs recorded; gate-level ALU/control equivalence |

The [testbench directory](tb/README.md) lists the 18 unit testbenches and [test runner](scripts/run_unit_tests.py). Tests print TESTBENCH: PASS or TESTBENCH: FAIL with error count. The ALU covers 00, 01, 7F, 80, FF as both operand positions and tests carry, borrow and signed overflow independently of the DUT implementation.

### The retirement trace: a common contract

```mermaid
flowchart LR
    ASM["Assembly program"] --> HEX["dsd8asm.py<br/>16-bit hex"]
    HEX --> G["dsd8sim.py<br/>ISA reference"]
    HEX --> R["tb_dsd8 + RTL<br/>clocked simulation"]
    G --> GT["gold.trace"]
    R --> DT["dut.trace"]
    GT --> D["Compare every field"]
    DT --> D
    D -->|match| P["Pass"]
    D -->|first mismatch| X["Find PC, instruction<br/>and failing field"]
```

*Figure 22. Independent reference comparison. A mismatched field is investigated at that instruction's clock/retire edge rather than looking blindly through the full waveform.*

Each line has ten fields: sequence, retiring PC, IR, RF write enable/address/data, memory write enable/address/data, and the flags after the instruction. Disabled write fields must be zero. Branches are detected by the following PC; OUT is not directly encoded as a memory write, so read-back and peripheral TBs are necessary. HLT has one final trace line; stalls must emit none. The reference is instruction-level, so it does not predict arbitrary cycle-dependent inputs.

| Signal example | Meaning |
| --- | --- |
| `0003 002 4650 1 3 0a 0 00 00 0000` | Third retirement: ADD at PC 002 writes R3=0A, no memory write, flags 0000 |
| `0004 003 b050 0 0 00 0 00 00 1010` | Fourth: CMP at PC 003 writes only flags (Z=1, C=1) |

---

## 12. Performance on Our Testbenches

The following are repository-reported results from the project's existing verification runs, not a new claim of official marks. The commands allow the teams to reproduce them using an installed HDL toolchain.

| Check | Command/evidence | Reported result |
| --- | --- | --- |
| RTL unit TBs | `make test` | **18/18 pass** |
| Local whole-program suite | `make conformance` | **24/24 matching traces**, including two supplied examples |
| Random whole-program tests | `make random` | **2,000/2,000 matches**, 257,330 retired instructions |
| Static lint / synthesis | `make lint`, [synthesis log](gds/dsd8/yosys/yosys_synth.log) | Both board tops lint; synthesis no latches reported |
| Gate-level substitution | `python3 gate_level/run_gl_unit_tests.py`; `python3 gate_level/run_gl_conformance.py` | 18/18 tests and 24/24 traces |
| Gate-level ALU/control equivalence | `sh gate_level/run_gl_equiv.sh` | 2^20 input combinations and 2,000,000 lock-step control cycles respectively, zero differences |
| Iris end-to-end | `make bench` | 230 runs (23 samples × 5 variants × 2 bus modes) reported trace/prediction match |
| CNN end-to-end | `make cnnbench` | 256 runs (64 samples × 4 variants, default blocking mode) reported trace/prediction match |

### Neural inference benchmark and interpretation

| Variant | Iris mean timed cycles | CNN mean timed cycles | Implementation |
| --- | ---: | ---: | --- |
| b0 | 43,155 | 1,199,872 | Software repeated-addition multiply |
| b1 | 24,427 | 788,109 | Software shift-and-add multiply |
| a0 | 2,163 | 56,772 | Looped hardware MAC, software activation |
| a2 | 2,062 | 55,116 | Looped hardware MAC, LUT activation |
| a4 | **1,078** | Not implemented | Unrolled MAC, LUT activation |

[![Mean simulated timed cycles for variants](doc/images/speedup.png)](doc/images/speedup.png)

*Figure 23. Log-scale timed cycles (smaller is better). Labels in the image use b0 repeated-addition as the baseline; the stronger b1 comparison is stated below.*

- Iris: b1/a4 = 24,427/1,078 = **22.7x** (95.6% fewer timed cycles); b0/a4 = 40.0x.
- CNN: b1/a2 = 788,109/55,116 = **14.3x** (93.0% fewer timed cycles); b0/a2 = 21.8x.
- Accuracy: reported 22/23 correct Iris predictions (**95.65%**) and 62/64 CNN predictions (**96.875%**). This describes classification against labels, distinct from agreement of the integer model and RTL traces.
- The timing region is marked by LED writes 1 and 2, and excludes one-time setup and the final argmax. These figures describe the compute region, not end-to-end wall-clock latency or performance on a physical chip.
- The best Iris figure combines hardware MAC, lookup activation and software unrolling; it should not be attributed solely to the hardware multiplier. Both workload comparisons use the same DSD-8 platform and quantised workload.

| Generated program | b0 | b1 | a0 | a2 | a4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Iris (words; 512 max) | 388 | 434 | 258 | 253 | 303 |
| CNN (words; 512 max) | 388 | 510 | 239 | 233 | - |

The CNN b1 uses 510/512 words (99.6%), leaving two words. This is a concrete reason why the streamed coefficients and looped implementation are necessary. See [Iris generator](nn/gen_programs.py), [CNN generator](cnn/gen_programs_cnn.py) and [benchmark scripts](scripts/) for the exact methodology.

---

## 13. Performance on Other Testbenches

An independent instructor-template harness (`tb/tb_dsd8.v`) and a reference ISA simulator (`tools/dsd8sim.py`) are present in the repository. They provide a common interface for testing the processor. The actual confidential instructor grading suite is a separate artifact: [tests/conformance/README.md](tests/conformance/README.md) explicitly distinguishes it from the stored programs.

| External test source | Evidence | Result |
| --- | --- | --- |
| Instructor specification Appendix B.1 | [sample01_multiply](tests/conformance/sample01_multiply.asm): 13×7 | Reported trace match; 51 instructions, 179 cycles, CPI 3.51; LEDs 5B (91) |
| Instructor specification Appendix B.2 | [sample02_popcount](tests/conformance/sample02_popcount.asm): population count | Reported trace match; 44 instructions, 158 cycles, CPI 3.59; R2=6 |
| Starter worked example | [tb_alu_example.v](tb/tb_alu_example.v) | Included in 18/18 unit TB result |
| Official T01-T40 grading suite | Actual instructor-supplied official programs/results | **Not available in this checkout; result not claimed** |
| Partner-team independently designed TB | No team name, TB or result included in the supplied files | **Not documented; pending evidence** |

The remaining 22 directed programs are **our local tests**, even though run through the common harness. Their reported performance is listed for reproducibility.

<details>
<summary><b>All 24 local-suite timing results</b></summary>

| Program | Rule | Instr. | Cycles | CPI |
| --- | --- | ---: | ---: | ---: |
| x01_ldi_all_regs | LDI into all 8 registers | 9 | 34 | 3.78 |
| x02_mov_nop | MOV chain; NOP changes nothing | 8 | 24 | 3.00 |
| x03_ldi_keeps_flags | LDI keeps flags | 7 | 25 | 3.57 |
| x04_same_reg_operands | rd = rs1 = rs2 | 5 | 18 | 3.60 |
| x05_dmem_uninit | unwritten DMEM reads 0x00 | 7 | 29 | 4.14 |
| x06_store_load | store/load at 0x00, 0xFF | 14 | 57 | 4.07 |
| x07_ld_keeps_flags | LD keeps flags | 10 | 39 | 3.90 |
| x08_add_carry | ADD carry/overflow boundaries | 8 | 30 | 3.75 |
| x09_sub_borrow | SUB borrow convention, V | 9 | 34 | 3.78 |
| x10_logic_clears_cv | AND/OR/XOR clear C and V | 8 | 30 | 3.75 |
| x11_shifts | shift carry; SHR logical | 6 | 22 | 3.67 |
| x12_cmp_no_write | CMP writes no register | 7 | 23 | 3.29 |
| x13_jmp | forward and backward JMP | 7 | 23 | 3.29 |
| x14_branches_taken | 8 conditions taken/not taken | 32 | 108 | 3.38 |
| x15_branch_keeps_flags | branches keep flags | 6 | 18 | 3.00 |
| x16_loop256 | loop of exactly 256 | 772 | 2,830 | 3.67 |
| x17_signed_compare | signed less-than from N xor V | 7 | 23 | 3.29 |
| x18_io_leds_switches | LEDs, switches, unmapped port | 9 | 34 | 3.78 |
| x19_slow_echo | SLOW_ECHO random stalls | 13 | 98 | 7.54 |
| x20_io_vs_dmem | I/O and DMEM independent | 7 | 27 | 3.86 |
| x21_bubble3 | bubble sort of 3 bytes | 56 | 216 | 3.86 |
| x22_asr | arithmetic shift from SHR | 6 | 22 | 3.67 |
| sample01_multiply | 13 x 7 by repeated addition | 51 | 179 | 3.51 |
| sample02_popcount | population count | 44 | 158 | 3.59 |

All 24 trace matches are reported by the existing [review record](doc/review_fixes.md). The table's instruction counts were also cross-checked against the repository's Python reference model; the cycle counts come from the project's recorded RTL timing results.
</details>

A partner-test result should be added only once the actual TB is available: preserve the partner team's source, record the commit tested, simulator/version, exact command, pass/fail counts, first difference and any correction. Do not substitute additional in-house tests for third-party evidence.

---

## 14. Performance Analysis

**CPI (cycles per instruction) = executed clock cycles / retired instructions.** It describes work per clock, not absolute speed. In a multi-cycle CPU it is instruction-mix dependent; delays such as I/O stalls add cycles but no retire events.

[![CPI by instruction class](doc/images/cpi_class.png)](doc/images/cpi_class.png)

*Figure 24. Nominal no-wait CPU cycles by instruction class. IN and OUT require additional cycles if the peripheral is not ready.*

| Class | Base cycles | Limiting stage |
| --- | ---: | --- |
| NOP, HLT | 2 | Fetch + decode |
| CMP, JMP, Bcc | 3 | Execute resolves flags or PC |
| LDI, arithmetic/logic/shifts, ST, IN/OUT | 4 | Write-back or memory/I/O commit |
| LD | 5 | Memory phase plus write-back |

[![CPI across local programs](doc/images/cpi_programs.png)](doc/images/cpi_programs.png)

*Figure 25. Recorded CPI by program: 3.00-4.14 without slow I/O; the SLOW_ECHO test reaches 7.54.*

For example, multiply: 179/51 = 3.51 CPI; slow echo: 98/13 = 7.54 CPI; timing demo: 61/13 = 4.69 CPI (47 base cycles +14 experimental wait cycles). A lower CPI alone is insufficient: accelerated inference spends many instructions on I/O but removes thousands of software multiply-loop instructions.

### Bottlenecks and quantified improvements

| Bottleneck | Evidence | Potential improvement (estimated, not measured) |
| --- | --- | --- |
| Separate DECODE | One decode cycle per instruction; 1/3.00 to 1/4.14 ≈ 24-33% of non-slow-I/O cycles | Merge decode with an appropriate neighbouring stage while preserving NOP/HLT behaviour and trace timing. If one cycle per instruction were eliminated, multiply would drop from 179 to 128 cycles (3.51 → 2.51 CPI). |
| Separate WRITEBACK | ALU result is combinationally available during E; writes take W | Commit simple LDI/ALU results in E if timing allows; potentially saves one cycle per relevant operation; revalidate flags and trace. |
| Byte-wide programmed I/O | Two operand writes cost at least eight CPU cycles per MAC, excluding operand preparation | Batch operands, separate weight ROM, or an auto-increment data source; reduce transfer and CPU overhead without changing ISA if exposed as peripheral. |
| ROM/RAM limits | Baseline CNN program b1 occupies 510 of 512 instructions; only 256 bytes DMEM | Compact loops, weight streaming/ROM or a board-ready memory peripheral. A larger ISA or RAM capacity would require specification changes. |
| MAC drain and saturation | Dependent reads wait for busy; 24-bit accumulator wraps | Interleave independent payload operations; monitor accumulator range and compare against integer reference; consider wider accumulator when appropriate. |
| No multiply/add-immediate instructions | 13×7 example requires 51 retired instructions; arithmetic loops need address and counter instructions | An ISA extension (future, outside frozen project) could reduce instruction count. Rework assembler, reference, RTL decoder/controller and full suite together. |
| Combinational RAM read and validity array | 2,048 data flip-flops and 256 valid bits when synthesized this way | Explore synchronous block RAM and a revised LD schedule; measure resource and timing trade-off instead of assuming a gain. |

The baseline is not an instruction pipeline. The peripheral's MAC pipeline has a theoretical internal throughput of one pair per clock under a suitable feeder, but the CPU itself does not supply one pair per clock. Future improvements must be validated for correctness, achievable clock period and resource cost with a comparable synthesis/implementation flow.

---

## 15. Key Takeaways and Reflection

This activity demonstrated a full hardware development cycle: interpret a frozen specification, assign interfaces and module ownership, implement and verify locally, integrate gradually, compare against a reference, review failures, measure performance and explain decisions. The most difficult debugging occurred at interfaces and commit edges rather than in individual combinational expressions.

| Challenge | What the project did | Lesson / how we would improve the next project |
| --- | --- | --- |
| Three engineers developing one design | Frozen module ports, documented ownership, shared top-level integration and PRs | Agree on control and retirement timing before coding; require interface changes to be reviewed by every affected owner. |
| Flag and PC timing at retirement | Bypassed flags on CMP and captured ir_pc | Distinguish the *current* sequential state from the value committed at the next edge. Use the first trace mismatch to localise the bug. |
| Correctness despite I/O wait cycles | Tested both fast and SLOW_ECHO devices, checked ready/write gating | Verify protocol invariants as well as outputs. Run varied wait lengths and compare architectural results independently of timing. |
| Passing traces masked reset and board defects | Repeated-reset and board-level TBs discovered behaviours absent from normal conformance | Verification closure needs an explicit coverage gap list, not only a green test count. |
| Software multiplication was expensive | Compared repeated addition and shift-and-add with hardware MAC | Use a strong software baseline and count actual instructions/cycles. Separate architectural and software optimization gains. |
| Neural-network coefficients challenged capacity | Embedded a small Iris model, used loops, streamed CNN coefficients in simulation | Create ROM/RAM budgets before designing software; distinguish a simulation-only test peripheral from deployable hardware. |
| Structural and physical implementation | Used gate-level checks plus synthesis/layout artifacts | Netlist correctness, lint, simulation, physical timing and signoff are different evidence. Do not claim fabricated-chip measurements from a design artifact. |

**Individual learning and teamwork.** The fetch work demonstrates how encoding, IR and PC interact; the datapath work demonstrates two's-complement flags, independent arithmetic testing and hardware acceleration; the controller and I/O work demonstrates FSM transitions, memory/reset semantics and back-pressure. Each member should be able to follow one real instruction from IR through their own module to retirement, explain the linked bug and test, and justify the design alternatives. Our shared review illustrates that responsibility for a module includes verification and communication, not only writing RTL.

**Independent learning from literature.** The design uses the course specification as the normative contract, clocked digital-design principles and textbook processor organization to reason about control/data paths, and published quantized-inference literature to motivate INT8 MACs, wider accumulation and integer requantisation. The implementation is our own simplified use of these ideas. The reference sources below should be read alongside measured results rather than used as a substitute for verification.

**Remaining verification gaps:** official T01-T40 results, an independently designed partner-team testbench result, exhaustive system correctness, fully stimulated UART receive in the starter reference harness, real CNN coefficient storage, and timing closure / re-signoff of the current RTL GDS revision. These are explicit limitations, not negative test results. Timing, area and power require a consistent target-specific flow.

---

## 16. Video Demonstration

**[Watch the project's video on YouTube](https://www.youtube.com/watch?v=9fCVmxet57M)** · [Project website](https://hamadbijarani.github.io/projects/sem-7/dsd8-processor.html)

The course requires a 5-10 minute explanation of the system and key results. The repository's existing video URL is retained. **The currently linked video is 10 minutes 41 seconds, exceeding the stated 10-minute maximum by 41 seconds.** Trim at least 41 seconds (preferably target 8–9 minutes) before final assessment. Its runtime was checked on YouTube; this report does not independently validate every spoken claim. The following is an eight-minute recording/checklist, not the existing video's timestamps. Each member should explain their own contribution in clear language.

| Suggested time | Visual / demonstration | Explain |
| --- | --- | --- |
| 0:00-0:45 | Figures 1-2, team slide | What the project is; baseline versus add-on and responsibilities |
| 0:45-2:00 | Figure 7 and clickable module schematics | Follow PC/ROM/IR → decoder → ALU/RAM/I/O → WB |
| 2:00-3:30 | Figures 13-19 | Clock, state, LDI + ADD, branch, memory, one ready stall, retire |
| 3:30-5:00 | Figure 6, actual 3×4 demonstration | Unlock accelerator, send activation/weight, product/accumulator, LEDs 0C |
| 5:00-6:15 | Test report / trace diff | Self-checking test method and a real reset/flags or I/O bug |
| 6:15-7:15 | Figures 23-25 | 22.7x/14.3x, precise baseline, CPI, accuracy and memory limits |
| 7:15-8:00 | Figure 12 and conclusion | Layout revision caveat, teamwork, lessons and improvements |

---

## Getting Started

Run from the repository root on a machine with the required EDA tools. For Debian/Ubuntu/Linux Mint:

```bash
sudo apt install python3 python3-numpy python3-matplotlib python3-pil iverilog verilator gtkwave
git clone https://github.com/iraslav/DSD8-gates_of_dispair.git
cd DSD8-gates_of_dispair

make all         # lint + unit TBs + local conformance
make random      # random-program regression
make gl          # gate-level tests and equivalence
make figures     # regenerate original waveform charts and animation
make input_demo  # live inputs → LEDs and seven-segment display
make waveform    # accelerator demonstration VCD
make bench       # assemble/run Iris variants
make cnnbench    # assemble/run CNN variants (simulation stream)
```

See [Makefile](Makefile) for definitions. Benchmark reports are generated at `build/nn/bench.md` and `build/cnn/bench.md`; figures and VCD output are under `build/`. The original [GDS-II guide](GDS-II_GUIDE.md) explains the separate Sky130 physical flow. `scripts/install_hooks.sh` installs the repository's local pre-push hook.

<details>
<summary><b>Try a three-instruction program and compare its trace</b></summary>

Save a file named `demo.asm` in the repository root:

```asm
LDI R1, 0x5B
OUT 0x02, R1
HLT
```

```bash
mkdir -p build/demo
python3 tools/dsd8asm.py demo.asm -o build/demo/demo.hex
python3 tools/dsd8sim.py build/demo/demo.hex --trace build/demo/gold.trace
iverilog -g2005 -s tb_dsd8 -o build/demo/tb.vvp '-Ptb_dsd8.TRACE_FILE="build/demo/dut.trace"' rtl/*.v sim/peripherals.v tb/tb_dsd8.v
vvp build/demo/tb.vvp "+IMEM=$(pwd)/build/demo/demo.hex"
diff -s build/demo/gold.trace build/demo/dut.trace
```

Three retire events should match; LEDs should show 5B. The trace itself does not encode the LED write, so observe the peripheral output or read-back behaviour separately.
</details>

## Repository Layout

| Directory | Contents |
| --- | --- |
| [rtl/](rtl/) | Processor, I/O bus, board tops and accelerator RTL |
| [tb/](tb/) | Self-checking unit testbenches, common conformance harness |
| [tests/conformance/](tests/conformance/) | 24 stored whole-program tests |
| [tools/](tools/) | Assembler and golden ISA simulators |
| [scripts/](scripts/) | Automated testing, figures, benchmark runners and GDS flow |
| [sim/](sim/) | Reference peripherals, timing and demonstration benches |
| [nn/](nn/), [cnn/](cnn/) | Quantized models and program generation |
| [gate_level/](gate_level/) | Structural implementation and verification |
| [doc/](doc/) | Bug records, schematics, report figures and team photos |
| [gds/dsd8/](gds/dsd8/) | Synthesis and physical design artifacts |
| [.github/workflows/](.github/workflows/) | Automated regression jobs |
| [deliverables/](deliverables/) | Report and website copies (may precede this README revision) |

[Explore the interactive repository diagram](https://gitdiagram.com/iraslav/DSD8-gates_of_dispair). It represents file organization, not electrical interconnect; use the system schematic for hardware. The [project guide PDF](PROJECT_GUIDE.pdf) explains the design from the ground up.

## References

**Course sources (normative requirements):**

1. A. Samejo, *The DSD-8 Processor: Design and Verification Specification*, v1.0, Sukkur IBA University, 2026.
2. A. Samejo, *DSD-8 Processor Project Kickoff* and *DSD8 Architecture and Toolchain Guide*, Sukkur IBA University, 2026.
3. Instructor feedback of 1 and 3 December 2026 and web-page reporting requirements.

**Tools and hardware design resources:**

4. IEEE Std 1364-2005, *IEEE Standard for Verilog Hardware Description Language*, 2006.
5. D. M. Harris and S. L. Harris, *Digital Design and Computer Architecture*, 2nd ed., Morgan Kaufmann, 2012.
6. D. A. Patterson and J. L. Hennessy, *Computer Organization and Design*, 5th ed., Morgan Kaufmann, 2014.
7. [Icarus Verilog](https://steveicarus.github.io/iverilog/) · [Verilator user guide](https://verilator.org/guide/latest/) · [GTKWave](https://gtkwave.sourceforge.net/)
8. [Yosys documentation](https://yosyshq.readthedocs.io/projects/yosys/en/latest/) · [Graphviz](https://graphviz.org/documentation/) · [LibreLane](https://librelane.readthedocs.io/) · [SkyWater PDK](https://skywater-pdk.readthedocs.io/) · [KLayout](https://www.klayout.de/)
9. [ModelSim/Questa](https://eda.sw.siemens.com/en-US/ic/questa/) · [EDA Playground](https://www.edaplayground.com/) · [VS Code](https://code.visualstudio.com/docs) · [GitHub Actions](https://docs.github.com/en/actions).
10. [Python documentation](https://docs.python.org/3/) · [NumPy](https://numpy.org/doc/) · [Matplotlib](https://matplotlib.org/stable/).

**Integer inference and workloads:**

11. B. Jacob et al., “Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference,” CVPR 2018. [Paper](https://arxiv.org/abs/1712.05877).
12. V. Sze et al., “Efficient Processing of Deep Neural Networks: A Tutorial and Survey,” *Proceedings of the IEEE*, 2017. [Paper](https://arxiv.org/abs/1703.09039).
13. [UCI Iris dataset](https://archive.ics.uci.edu/dataset/53/iris) and [MNIST dataset (CVDF mirror used by the training script)](https://github.com/cvdfoundation/mnist).
14. [Project website](https://hamadbijarani.github.io/projects/sem-7/dsd8-processor.html), [repository code and history](https://github.com/iraslav/DSD8-gates_of_dispair), [bug log](doc/bug_log.md), and [review record](doc/review_fixes.md).

---

## Appendix A. The DSD-8 Story: The Little Machine That Could Think

*An adventure inside a microprocessor, from logic gates to artificial intelligence.*

How can a tiny 8-bit processor without a multiplication instruction run a neural network? Follow the story of DSD-8 through eight short chapters to discover how its components work together, why we built our accelerator, and what it achieves.

**Click any chapter below to unfold the story.** No background in digital system design is required.

<details>
<summary><b>Chapter 1: The impossible mission</b></summary>

<table width="100%">
<tr>
<td>

Imagine a microscopic city hidden inside a computer chip.

There are no people, no cars, and no streets. Just thousands of tiny electronic gates communicating in the only language they understand: zeros and ones.

This city is called **DSD-8**.

One day, the city receives an unusual mission.

Given four measurements of a mysterious Iris flower, it must figure out which of three species it belongs to.

There is just one problem.

DSD-8 is an incredibly simple machine. It has very little memory, works with eight bits of data at a time, and does not even have a multiplication instruction.

How could something so simple accomplish a task associated with artificial intelligence?

To find out, we must enter the city.

</td>
</tr>
</table>

</details>

<details>
<summary><b>Chapter 2: A city that runs on a heartbeat</b></summary>

<table width="100%">
<tr>
<td>

Deep inside DSD-8, a clock begins ticking.

*Tick. Tick. Tick.*

Every component follows this rhythm.

At the centre of the city sits the **Control Unit**, a tireless coordinator responsible for keeping everything organised.

Beside it stands the **Instruction Memory**, a library containing up to 512 instructions.

The **Program Counter** acts as a bookmark, keeping track of which instruction comes next.

The first instruction arrives.

```asm
LDI R1, 5
```

The **Instruction Decoder**, the city's translator, examines the command.

"Put the number five into register one."

The Control Unit sends the necessary signals, and the number is stored.

The bookmark moves forward. Another instruction arrives.

```asm
LDI R2, 5
```

The number five is stored in register two as well.

The city is coming to life.

</td>
</tr>
</table>

</details>

<details>
<summary><b>Chapter 3: The calculator and its eight drawers</b></summary>

<table width="100%">
<tr>
<td>

The city's workshop contains eight small drawers named R0 through R7. These are its **Registers**.

They keep important numbers within immediate reach.

At the centre of the workshop stands the **Arithmetic Logic Unit (ALU)**, the city's mathematician.

A new instruction arrives.

```asm
ADD R3, R1, R2
```

The ALU takes the two numbers, five and five, calculates their sum, and the result is written into drawer R3.

Ten!

<p align="center"><img src="doc/images/story/register_drawers.svg" alt="Eight registers, two inputs to the ALU and the result written back to R3" width="680"></p>

*A simple addition taking place inside DSD-8.*

The ALU also produces four indicator flags that record important information about the result: Zero (Z), Negative (N), Carry (C) and Overflow (V).

These flags allow DSD-8 to make decisions later. A comparison instruction, for example, can set the Zero flag when two numbers are equal, and a conditional branch can use that flag to choose the next instruction.

If two numbers are equal, a conditional branch can load its target; otherwise, execution continues at the next instruction.

Suddenly, the city is doing more than arithmetic. It is following the logic of a program.

</td>
</tr>
</table>

</details>

<details>
<summary><b>Chapter 4: The secret behind every instruction</b></summary>

<table width="100%">
<tr>
<td>

Every task in the city follows a carefully organised routine.

<p align="center"><img src="doc/images/story/instruction_cycle.svg" alt="The five instruction-cycle steps: fetch, decode, execute, memory or I/O if needed, and write back if required" width="560"></p>

Not every instruction requires every step. DSD-8 can also enter a separate halted state when its work is finished.

Some tasks finish quickly. Others need to visit the city's warehouse, its **Data RAM**, which can store 256 bytes of information.

Some must communicate with the outside world through the **I/O Bus**.

Thousands of electronic signals work together, all synchronised by the ticking clock.

Everything seems to be working perfectly.

Until the flower classification task begins.

</td>
</tr>
</table>

</details>

<details>
<summary><b>Chapter 5: The crisis</b></summary>

<table width="100%">
<tr>
<td>

Recognising the flower requires running a neural network.

And neural networks demand multiplication.

Lots of multiplication.

The ALU looks at the problem.

"I can add, subtract, compare and shift. But nobody ever taught me how to multiply directly."

Of course, DSD-8 can calculate multiplication through a series of simpler instructions.

For example, it could multiply three by four by adding three four times.

```text
3 + 3 + 3 + 3 = 12
```

A shift-and-add routine can do better, but even that requires many instructions when a neural network needs repeated multiplications and additions.

The clock keeps ticking.

The city is working hard, but progress is slow.

What if, instead of forcing the ALU to do everything, we gave the city a specialist?

</td>
</tr>
</table>

</details>

<details>
<summary><b>Chapter 6: The mysterious locked laboratory</b></summary>

<table width="100%">
<tr>
<td>

Hidden behind the city's I/O network is a mysterious laboratory.

Its door is locked.

The processor's program sends a secret key, `0xA5`, to I/O port `0x5F`.

The laboratory awakens.

This is the **Neural Network Accelerator**, a specialist built specifically for mathematical operations used in artificial intelligence.

The processor sends two numbers: three and four.

```asm
LDI R1, 0xA5
OUT 0x5F, R1     ; Unlock the accelerator
LDI R1, 1
OUT 0x52, R1     ; Clear the accumulator
LDI R1, 3
OUT 0x50, R1     ; Send the first number
LDI R1, 4
OUT 0x51, R1     ; Send the second number and start a MAC
IN  R3, 0x53     ; Read the low byte of the result
```

The accelerator multiplies them and accumulates the result (the low byte is sufficient for this small positive example).

Twelve!

But its real power lies in performing sequences of multiplications and additions efficiently, skipping unnecessary multiplication work involving zeros and using lookup tables for activation functions.

When a requested result is not ready, the I/O handshake tells the processor to wait. When the answer is ready, the processor collects it.

<p align="center"><img src="doc/images/story/accelerator_lab.svg" alt="The DSD-8 CPU sends operands to its neural-network accelerator and reads results through the I/O bus" width="680"></p>

*The specialist accelerator communicates with the original processor through its existing I/O bus.*

The original city has not been rebuilt. Its language has not changed.

It has simply gained a powerful new specialist.

</td>
</tr>
</table>

</details>

<details>
<summary><b>Chapter 7: The final test</b></summary>

<table width="100%">
<tr>
<td>

The flower classification begins again.

Numbers travel between registers, memory and the accelerator. Multiplications are performed. Results are accumulated. Activation functions are applied.

Finally, the program selects its predicted flower species.

But how much difference did the new laboratory actually make?

<p align="center"><img src="doc/images/story/iris_benchmark.svg" alt="Iris mean cycles: 24,427 baseline and 1,078 accelerated, 22.7 times speedup; MNIST CNN speedup 14.3 times; Iris accuracy 95.65 percent" width="680"></p>

The best accelerated variant uses about 4.4% of the software shift-and-add baseline’s timed cycles (excluding setup and final argmax).

The project also reports **14.3x speedup** on its small MNIST CNN demo and **95.65% Iris test accuracy** (22 out of 23 test samples).

These are simulation results reported by our project, measured against DSD-8 running its own software shift-and-add baseline, not against a GPU or desktop CPU. The network was trained separately; DSD-8 performs inference.

The little machine that did not even have a multiplication instruction can now execute neural-network inference remarkably more efficiently.

See the [full benchmark results](#12-performance-on-our-testbenches) for the different software and hardware variants.

</td>
</tr>
</table>

</details>

<details>
<summary><b>Chapter 8: The beauty of simplicity</b></summary>

<table width="100%">
<tr>
<td>

Zoom out from the city.

The laboratory disappears. The drawers disappear. The library disappears.

All that remains is a network of wires, registers, flip-flops and logic gates.

None of those gates understands mathematics. None understands flowers. None understands artificial intelligence.

Each performs a simple operation.

Yet, when thousands of them are arranged in just the right way, something extraordinary emerges.

A programmable machine capable of calculation, memory, decision-making and even neural-network inference.

<p align="center"><img src="doc/images/gds_chip.png" alt="DSD-8 chip layout in the SkyWater 130 nm technology" width="600"></p>

*From individual logic gates to a complete chip layout: the project's historical SkyWater 130 nm ASIC layout; see Section 8 for its revision limitation.*

**That is the beauty of digital system design.**

**That is DSD-8.**

</td>
</tr>
</table>

</details>
