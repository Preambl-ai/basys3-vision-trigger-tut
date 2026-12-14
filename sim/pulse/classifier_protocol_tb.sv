`timescale 1ns/1ps
module classifier_protocol_tb;
    `include "classifier_driver.svh"

    task automatic load_total(input logic signed [11:0] weight);
        configure(0,0,0,0);
        for(integer i=0;i<9;i=i+1) configure(1,i,(i==8)?weight:12'sd0,0);
        configure(2,0,0,0);
    endtask

    task automatic send_pulse(input integer tag);
        begin_frame(tag,0);
        for(integer i=0;i<1001;i=i+1) send_sample((i==200)?16'sd100:16'sd0);
    endtask

    task automatic expect_result(input logic signed [43:0] margin,input integer tag);
        for(integer i=1;i<=1013;i=i+1) begin
            @(posedge clk); #1;
            if(i<1013 && out_valid) $fatal(1,"Early result");
        end
        if(!out_valid || out_margin!==margin || out_tag!==tag || out_peak!==10'd200 ||
            out_status!==0 || out_label!==((margin>=0)?2'sd0:2'sd1))
            $fatal(1,"Wrong synthetic pulse result");
    endtask

    task automatic reset_and_check;
        reset_classifier();
        repeat(1020) begin
            @(posedge clk); #1;
            if(out_valid || dut.statistics_valid || frame_ready || sample_ready || configured)
                $fatal(1,"Cancelled frame leaked after reset");
        end
    endtask

    initial begin
        reset_classifier();
        frame_valid=1; sample_valid=1; frame_tag=123; sample_data=100;
        repeat(12) begin
            @(posedge clk); #1;
            if(frame_ready || sample_ready || out_valid) $fatal(1,"Unconfigured frame accepted");
        end
        // Configuration takes priority over the held header, including its
        // activation edge. Remove the pending header before the following edge.
        load_total(1); frame_valid=0; sample_valid=0;

        // Header and sample on the same edge: only the header can transfer.
        sample_valid=1; sample_data=32767;
        begin_frame(1,0); sample_valid=0;
        for(integer i=0;i<1000;i=i+1) send_sample(0);
        repeat(1100) begin
            @(posedge clk); #1;
            if(out_valid || !sample_ready || cfg_ready || frame_ready)
                $fatal(1,"Truncated frame did not wait for its last sample");
        end
        reset_and_check();

        // Reset a partly overwritten buffer, then classify a fully new frame.
        load_total(1); begin_frame(2,0);
        repeat(17) send_sample(-32768);
        reset_and_check();
        load_total(1); send_pulse(3); expect_result(12800,3); consume();

        // Reset during scan, its drain edge, statistics handoff and MAC work.
        for(integer stage=0;stage<4;stage=stage+1) begin
            send_pulse(10+stage);
            case(stage)
                0: repeat(10) @(posedge clk);
                1: repeat(1002) @(posedge clk);
                2: repeat(1003) @(posedge clk);
                3: repeat(1007) @(posedge clk);
            endcase
            #1; reset_and_check(); load_total(1);
        end
        send_pulse(20); expect_result(12800,20);
        reset_and_check(); load_total(1);

        // A held config request is blocked even during a long sample gap.
        begin_frame(30,0);
        cfg_valid=1; cfg_opcode=0;
        repeat(100) begin
            @(posedge clk); #1;
            if(cfg_ready || cfg_done || cfg_error || !sample_ready)
                $fatal(1,"Configuration changed a partial frame");
        end
        for(integer i=0;i<1001;i=i+1) send_sample((i==200)?16'sd100:16'sd0);
        expect_result(12800,30);
        frame_valid=1; sample_valid=1;
        repeat(12) begin
            @(posedge clk); #1;
            if(cfg_ready || cfg_done || frame_ready || sample_ready || !out_valid || out_margin!==44'sd12800)
                $fatal(1,"Update/header changed stalled classification");
        end
        consume();
        if(!cfg_ready || frame_ready) $fatal(1,"Configuration did not resume with priority");
        @(posedge clk); #1;
        if(!cfg_done || cfg_error) $fatal(1,"Held configuration not accepted after delivery");
        cfg_valid=0; frame_valid=0; sample_valid=0;
        // Complete the staged replacement and classify the same waveform again.
        for(integer i=0;i<9;i=i+1) configure(1,i,(i==8)?-12'sd1:12'sd0,0);
        configure(2,0,0,0);
        send_pulse(31); expect_result(-12800,31); consume();
        load_total(1);

        // Always-ready consumer and uninterrupted sample delivery across frames.
        out_ready=1;
        for(integer row=0;row<20;row=row+1) begin
            send_pulse(100+row); expect_result(12800,100+row);
            @(posedge clk); #1;
            if(out_valid || !frame_ready) $fatal(1,"Repeated frame failed to return idle");
        end
        out_ready=0;
        repeat(1020) begin @(posedge clk); #1; if(out_valid) $fatal(1,"Duplicate frame result"); end
        $display("PASS: unconfigured/header arbitration, truncated frames, seven reset boundaries, buffer reuse, blocked/resumed updates and 20 continuous-ready frames");
        $finish;
    end
endmodule
