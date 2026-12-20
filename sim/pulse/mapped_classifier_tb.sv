`timescale 1ns/1ps
// Same port-level waveform checks on a Vivado mapped functional netlist.
module mapped_classifier_tb;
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
    pulse_fit_top dut (.*);
    initial begin #50000000; $fatal(1,"Mapped simulation watchdog expired"); end
    logic [63:0] corpus [0:1021*11-1];
    logic [11:0] banks [0:35];
    string frames_file,banks_file;
    integer base,tag;

    // The analysis shell registers both directions. Pulse commands once and
    // wait for the registered acknowledgement; it is not a normal controller.
    task automatic configure(input logic [1:0] opcode,input integer index,
                             input logic signed [11:0] coefficient);
        @(negedge clk);
        if(!cfg_ready) $fatal(1,"Mapped config not ready");
        cfg_valid=1; cfg_opcode=opcode; cfg_index=index; cfg_coefficient=coefficient;
        @(posedge clk); #1;
        @(negedge clk); cfg_valid=0;
        repeat(2) @(posedge clk); #1;
        if(!cfg_done || cfg_error) $fatal(1,"Mapped parameter command failed");
    endtask

    task automatic begin_frame(input integer tag,input logic [1:0] status);
        @(negedge clk);
        if(!frame_ready) $fatal(1,"Mapped header not ready");
        frame_valid=1; frame_tag=tag; frame_status=status;
        @(posedge clk); #1;
        @(negedge clk); frame_valid=0;
        repeat(2) @(posedge clk); #1;
        if(!sample_ready) $fatal(1,"Mapped sample stream not ready");
    endtask

    task automatic send_sample(input logic signed [15:0] value);
        @(negedge clk); sample_valid=1; sample_data=value;
        @(posedge clk); #1;
    endtask

    task automatic consume;
        @(negedge clk); out_ready=1;
        @(posedge clk); #1;
        @(negedge clk); out_ready=0;
        repeat(2) @(posedge clk); #1;
        if(out_valid) $fatal(1,"Mapped result not consumed");
    endtask

    task automatic verify(input integer bank,input integer row);
        if(!out_valid || $signed(out_margin)!==$signed(corpus[base+1013+2*bank]) ||
            $signed(out_label)!==$signed(corpus[base+1014+2*bank]) ||
            out_status!==corpus[base+1003][7:0] || out_peak!==corpus[base+1002][9:0] || out_tag!==tag)
            $fatal(1,"Mapped waveform mismatch bank=%0d row=%0d margin=%0d label=%0d status=%0d peak=%0d",bank,row,out_margin,out_label,out_status,out_peak);
    endtask

    initial begin
        // Fixed relative defaults avoid Windows batch-loader splitting of '='
        // in plusargs. Optional overrides remain useful in other simulators.
        if(!$value$plusargs("FRAMES=%s",frames_file)) frames_file="frozen-frames.mem";
        if(!$value$plusargs("BANKS=%s",banks_file)) banks_file="vectors/banks.mem";
        $readmemh(frames_file,corpus);
        $readmemh(banks_file,banks);
        // glbl.GSR startup lasts 100 ns in the vendor simulation library.
        #200;
        repeat(4) @(posedge clk);
        @(negedge clk); reset=0;
        repeat(3) @(posedge clk); #1;
        if(configured || out_valid) $fatal(1,"Mapped reset failed");
        for(integer bank=0;bank<4;bank=bank+1) begin
            configure(0,0,0);
            for(integer i=0;i<9;i=i+1) configure(1,i,banks[bank*9+i]);
            configure(2,0,0);
            for(integer row=0;row<11;row=row+1) begin
                base=row*1021; tag=bank*11+row;
                begin_frame(tag,corpus[base+1001][1:0]);
                for(integer i=0;i<1001;i=i+1) send_sample(corpus[base+i][15:0]);
                // One extra input register and one extra output register.
                @(negedge clk); sample_valid=0;
                for(integer cycle=1;cycle<=1015;cycle=cycle+1) begin
                    @(posedge clk); #1;
                    if(cycle<1015 && out_valid) $fatal(1,"Mapped pipeline returned early");
                end
                verify(bank,row);
                repeat(2) begin @(posedge clk); #1; verify(bank,row); end
                consume();
            end
        end
        $display("PASS: 44 mapped waveform classifications, exact margins/labels/peaks/status/tags and 1015-clock harness latency (1013-clock core plus two boundary registers)");
        $finish;
    end
endmodule
