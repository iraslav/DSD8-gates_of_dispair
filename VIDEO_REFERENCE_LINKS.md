# Reference Videos for the DSD-8 Project Video

This file collects YouTube videos found by researching the web (browser search) that are **good reference models** for the ~10-minute self-explanatory video the teacher expects for the DSD-8 project.

- Project: **DSD-8** — an 8-bit Harvard-architecture processor (Verilog) with an int8 neural-network accelerator (MAC + requant + LUT), plus a 4-class CNN streaming workload. Verified RTL, golden simulators, trace conformance, benchmarks (39.7x / 20.8x speedups), GTKWave waveform.
- Goal of our video: ~10 minutes, self-explanatory, presented by 3 students.
- Rule applied: prefer videos that are **student team project presentations / walkthroughs** (multi-student teams) over solo tutorials, so the format matches a 3-student presentation.

> Note: durations are as shown on YouTube at research time. Links are provided so each team member can watch and take notes.

---

## A. Most directly similar — custom CPU + neural-network accelerator on FPGA (project style)

1. **FPGA CPU Design: Build an 8-bit Processor from Scratch** (37:17)
   - https://www.youtube.com/watch?v=_Xn8PQH4AtA
   - Walks through building an 8-bit processor on an FPGA from scratch — closest analogue to our DSD-8 CPU. Use for structure: ISA → datapath → control → memory → testbench.

2. **We Designed Our Own 32-bit CPU 🤯 RISC-V in Verilog on FPGA** (12:42)
   - https://www.youtube.com/watch?v=oNY6AHV_mL4
   - Team-style project walkthrough of a custom CPU in Verilog on FPGA. Good model for a 3-student presentation tone and pacing (~12 min).

3. **My 8bit CPU design in Verilog FPGA for iCE401K**
   - https://www.youtube.com/watch?v=Oae_hZtOnoQ
   - Compact 8-bit CPU on FPGA; useful for showing a minimal self-contained demo.

4. **Convolutional Neural Network (CNN) processor design on VHDL/Verilog** (10:32)
   - https://www.youtube.com/watch?v=jNghOgv5ix4
   - ~10 minutes exactly; covers translating a neural network into hardware, design considerations, conv layers. Directly mirrors our CNN extension. Strong reference for length and self-explanatory style.

5. **Custom Python-to-Verilog infrastructure used to implement a digit-classifying neural net on DE1-SoC** (29:10)
   - https://www.youtube.com/watch?v=w3I1DwIM_Wg
   - Python model → quantization → Verilog implementation on FPGA; mirrors our nn/ + cnn/ + RTL flow. Use for explaining the software-to-hardware pipeline.

6. **Hardware Neural Network Accelerator (without IPs) | Team Silicon Synapse | Chennai Institute of Tech**
   - https://www.youtube.com/watch?v=sykJr_r906o
   - Team project (named team) implementing a CNN directly in RTL without IP cores; streaming dataflow, fixed-point, quantization. Closest in spirit to our "no IP, full RTL control" approach. Good 3-student team model.

---

## B. Neural-network / CNN accelerator on FPGA (methodology + demos)

7. **🧠⚡ FPGA-Based Efficient Ternary Neural Network Accelerator for Digit Recognition** (9:59)
   - https://www.youtube.com/watch?v=iYAyQi7S89E
   - ~10 min, self-contained project presentation: ternary weights, MAC units, streaming, COE files, Verilog top module. Excellent length match.

8. **How to build a Neural Network That Runs on an FPGA (Zero Software)** (13:20)
   - https://www.youtube.com/watch?v=4xyaBSdjAFY
   - End-to-end NN running entirely on FPGA; good for the "inference on hardware" narrative.

9. **How to Put AI on an FPGA – Simple FFN (Part 4)** (8:21)
   - https://www.youtube.com/watch?v=4dznf3L1nl0
   - Modular feed-forward network in Verilog; useful for explaining MAC + activation + requantization stages.

10. **How to Build a Neural Network on an FPGA**
    - https://www.youtube.com/watch?v=3qtMs5jD-OY
    - HLS-to-Verilog NN pipeline; useful contrast for explaining our hand-written RTL approach.

11. **FPGA Based Hardware Acceleration for Deep Neural Networks || Neural Networks on FPGA || Verilog HDL** (15:59)
    - https://www.youtube.com/watch?v=xRokSAp12Tg
    - Conceptual overview of NN-on-FPGA architecture (PEs, control unit, CPU↔accelerator). Good for the "motivation & architecture" section.

12. **Bit Serial Neural Computation Engine: Full Project Walkthrough** (35:01)
    - https://www.youtube.com/watch?v=rXZrRF-wMIU
    - Full project walkthrough of a neural compute engine; use for verification/benchmark storytelling.

---

## C. Student project presentations / senior-design demos (format & delivery reference)

13. **PYNQ-Z2 FPGA Deep Learning Hardware Accelerator | Senior Design Final Demo Presentation | UT Austin** (5:00)
    - https://www.youtube.com/watch?v=mWjgwKw-mH8
    - Senior-design final demo presentation format; team of students presenting a DL accelerator. Good model for demo + results slides.

14. **Hardware-Accelerated Encrypted Edge Detection on PYNQ-Z2** (2:34)
    - https://www.youtube.com/watch?v=4_OC_WYPiUM
    - Short FPGA project demo; useful for "compact demo" pacing.

15. **Top VLSI Projects using Open Source Tools in 2026 | Beginner to Advance level | Designing GPU unit** (19:09)
    - https://www.youtube.com/watch?v=96BasmEIQ7k
    - Survey of VLSI/student projects; useful for framing and scope of a student project video.

---

## Suggested 10-minute structure for our 3-student video (derived from the above)

- 0:00–1:00  Intro & motivation (3 students: who, what, why) — team + project title + problem statement.
- 1:00–2:30  Architecture overview (CPU + NN accelerator + I/O bus) — block diagram, Harvard arch, 8 registers, ALU, memories.
- 2:30–4:00  ISA & programming model — assembler, golden simulators, conformance traces.
- 4:00–5:30  NN accelerator deep-dive — MAC, zero-skip, 24-bit acc, requant, LUT activation, unlock key, ports.
- 5:30–7:00  Verification — unit benches, conformance, GTKWave waveform demo (accumulator/LEDs = 0x0C).
- 7:00–8:30  Results & benchmarks — 22/23 NN accuracy, 39.7x/22.5x speedup; CNN 62/64, 20.8x/13.7x.
- 8:30–9:30  Live demo — run make waveform / make bench output / LED class output.
- 9:30–10:00 Conclusion, contributions per student, Q&A invite.

## Notes for the team

- Keep it self-explanatory: assume the viewer is the teacher; define every acronym (MAC, RTL, VCD, LUT) on first use.
- Show, don't just tell: use GTKWave screenshots and the bench.md tables; these are the "outputs worth showing" from README.
- Each of the 3 students should own ~3 minutes and introduce their part, matching the team-presentation style of videos #2, #6, and #13.
- Avoid over-running 10 minutes: trim the CNN extension to a 30-second mention unless the teacher wants both workloads.
