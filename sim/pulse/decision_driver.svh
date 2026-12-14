// Shared testbench wiring and race-free falling-edge request drivers.
logic clk = 0, reset = 1;
always #5 clk = ~clk;
logic in_valid = 0, in_ready;
logic [287:0] in_statistics = 0;
logic [3:0] in_status = 0;
logic [31:0] in_tag = 0;
logic out_valid, out_ready = 0;
logic signed [43:0] out_margin;
logic signed [1:0] out_label;
logic [7:0] out_status;
logic [31:0] out_tag;
logic cfg_valid = 0, cfg_ready;
logic [1:0] cfg_opcode = 0;
logic [3:0] cfg_index = 0;
logic signed [11:0] cfg_coefficient = 0;
logic cfg_done, cfg_error, configured;
logic signed [11:0] coefficients [0:8];
logic signed [31:0] values [0:8];
pulse_decision dut (.*);

initial begin
    #20000000;
    $fatal(1, "Simulation watchdog expired");
end

task automatic reset_engine;
    @(negedge clk);
    reset = 1; in_valid = 0; cfg_valid = 0; out_ready = 0;
    #1;
    if (in_ready || cfg_ready) $fatal(1, "Ready asserted during reset");
    repeat (2) @(posedge clk);
    #1;
    if (configured || out_valid || cfg_done || cfg_error)
        $fatal(1, "Reset failed to clear protocol state");
    reset = 0;
endtask

task automatic command(input logic [1:0] opcode, input logic [3:0] index,
                       input logic signed [11:0] coefficient, input logic error);
    @(negedge clk);
    cfg_valid = 1; cfg_opcode = opcode; cfg_index = index;
    cfg_coefficient = coefficient;
    #1;
    if (!cfg_ready || in_ready) $fatal(1, "Configuration arbitration failed");
    @(posedge clk); #1;
    if (!cfg_done || cfg_error !== error)
        $fatal(1, "Configuration response opcode=%0d index=%0d expected error=%0d", opcode,index,error);
    cfg_valid = 0;
endtask

task automatic load_bank;
    command(0,0,0,0);
    for (integer i=0; i<9; i=i+1) command(1,i,coefficients[i],0);
    command(2,0,0,0);
    if (!configured) $fatal(1, "Activation failed");
endtask

task automatic launch(input logic [3:0] status, input logic [31:0] tag);
    @(negedge clk);
    for (integer i=0; i<9; i=i+1) in_statistics[32*i +: 32] = values[i];
    in_status = status; in_tag = tag; in_valid = 1;
    #1;
    if (!in_ready) $fatal(1, "Expected request readiness");
    @(posedge clk); #1;
    in_valid = 0;
    // Mutate input pins immediately after capture: request must be isolated.
    in_statistics = '1; in_status = 15; in_tag = ~tag;
endtask

task automatic deliver;
    @(negedge clk); out_ready = 1;
    @(posedge clk); #1;
    if (out_valid) $fatal(1, "Result not consumed");
    out_ready = 0;
endtask
