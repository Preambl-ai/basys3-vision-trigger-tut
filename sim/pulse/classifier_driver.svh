logic clk=0,reset=1;
always #5 clk=~clk;
logic frame_valid=0,frame_ready;
logic [31:0] frame_tag=0;
logic [1:0] frame_status=0;
logic sample_valid=0,sample_ready;
logic signed [15:0] sample_data=0;
logic out_valid,out_ready=0;
logic signed [43:0] out_margin;
logic signed [1:0] out_label;
logic [7:0] out_status;
logic [31:0] out_tag;
logic [9:0] out_peak;
logic cfg_valid=0,cfg_ready;
logic [1:0] cfg_opcode=0;
logic [3:0] cfg_index=0;
logic signed [11:0] cfg_coefficient=0;
logic cfg_done,cfg_error,configured;
pulse_classifier dut (.*);

initial begin #50000000; $fatal(1,"Waveform simulation watchdog expired"); end

task automatic reset_classifier;
    @(negedge clk);
    reset=1; frame_valid=0; sample_valid=0; cfg_valid=0; out_ready=0;
    #1;
    if(frame_ready || sample_ready || cfg_ready) $fatal(1,"Ready asserted in reset");
    repeat(2) @(posedge clk); #1;
    if(out_valid || configured || cfg_done || cfg_error) $fatal(1,"Reset did not clear classifier");
    reset=0;
endtask

task automatic configure(input logic [1:0] opcode,input logic [3:0] index,
                         input logic signed [11:0] coefficient,input logic error);
    @(negedge clk);
    cfg_valid=1; cfg_opcode=opcode; cfg_index=index; cfg_coefficient=coefficient;
    #1;
    if(!cfg_ready || frame_ready) $fatal(1,"Config arbitration failed");
    @(posedge clk); #1;
    if(!cfg_done || cfg_error!==error) $fatal(1,"Bad configuration acknowledgement");
    cfg_valid=0;
endtask

task automatic begin_frame(input logic [31:0] tag,input logic [1:0] status);
    @(negedge clk);
    frame_valid=1; frame_tag=tag; frame_status=status;
    #1;
    if(!frame_ready || sample_ready) $fatal(1,"Header handshake failed");
    @(posedge clk); #1;
    frame_valid=0; frame_tag=~tag; frame_status=~status;
endtask

task automatic send_sample(input logic signed [15:0] value);
    @(negedge clk); sample_valid=1; sample_data=value;
    #1;
    if(!sample_ready || frame_ready) $fatal(1,"Sample handshake failed");
    @(posedge clk); #1;
    sample_valid=0; sample_data=~value;
endtask

task automatic consume;
    @(negedge clk); out_ready=1;
    @(posedge clk); #1;
    if(out_valid) $fatal(1,"Result not consumed");
    out_ready=0;
endtask
