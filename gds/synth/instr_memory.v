// instr_memory.v -- 512 x 16 read-only memory, loaded by $readmemh
// Owner: member A
// Spec: Section 5.4. Port list is FROZEN.

module instr_memory #(
    parameter IMAGE = "program.hex"
) (
    input  wire       clk,
    input  wire [8:0] addr,
    output wire [15:0] data
);

    reg [15:0] mem [0:511];
    initial begin
        // Use a synthesis-time constant filename. Simulation-specific
        // $value$plusargs overrides are intentionally omitted from this GDS copy.
        $readmemh("cpu_test.hex", mem);
    end

    assign data = mem[addr];

    wire unused_clk = clk;

endmodule
