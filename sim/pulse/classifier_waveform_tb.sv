`timescale 1ns/1ps
module classifier_waveform_tb;
    `include "classifier_driver.svh"
    logic [63:0] corpus [0:1021*1000-1];
    logic [11:0] banks [0:35];
    integer count,base,tag,statistics_seen;
    string frames_file,banks_file;

    task automatic check_result(input integer row,input integer bank);
        if(!out_valid || $signed(out_margin)!==$signed(corpus[base+1013+2*bank]) ||
            $signed(out_label)!==$signed(corpus[base+1014+2*bank]) ||
            out_status!==corpus[base+1003][7:0] || out_peak!==corpus[base+1002][9:0] || out_tag!==tag)
            $fatal(1,"Waveform decision mismatch frame=%0d bank=%0d margin=%0d label=%0d status=%0d peak=%0d",row,bank,out_margin,out_label,out_status,out_peak);
    endtask

    initial begin
        if(!$value$plusargs("FRAMES=%s",frames_file) || !$value$plusargs("BANKS=%s",banks_file) ||
            !$value$plusargs("COUNT=%d",count)) $fatal(1,"Missing classifier arguments");
        if(count<1 || count>1000) $fatal(1,"Invalid frame count");
        $readmemh(frames_file,corpus,0,count*1021-1);
        $readmemh(banks_file,banks);
        reset_classifier();
        for(integer bank=0;bank<4;bank=bank+1) begin
            configure(0,0,0,0);
            for(integer i=0;i<9;i=i+1) configure(1,i,banks[bank*9+i],0);
            configure(2,0,0,0);
            for(integer row=0;row<count;row=row+1) begin
                base=row*1021; tag=bank*count+row;
                begin_frame(tag,corpus[base+1001][1:0]);
                // A held update must be blocked during capture, processing and output stalls.
                cfg_valid=1; cfg_opcode=0;
                for(integer i=0;i<1001;i=i+1) begin
                    if((row+i)%41==0) begin
                        @(negedge clk); sample_valid=0; sample_data=16'h7fff;
                        @(posedge clk); #1;
                        if(out_valid || cfg_ready || cfg_done) $fatal(1,"Frame gap changed protocol state");
                    end
                    send_sample(corpus[base+i][15:0]);
                    if(cfg_ready || cfg_done || cfg_error || out_valid)
                        $fatal(1,"In-flight config or early output");
                end
                sample_valid=1; sample_data=16'h8000; frame_valid=1;
                statistics_seen=0;
                for(integer clock_count=1;clock_count<=1013;clock_count=clock_count+1) begin
                    if(sample_ready || frame_ready || cfg_ready) $fatal(1,"Busy pipeline accepted input");
                    @(posedge clk); #1;
                    if(cfg_done || cfg_error) $fatal(1,"In-flight update responded");
                    if(dut.statistics_valid) begin
                        statistics_seen=statistics_seen+1;
                        if(clock_count!=1003 || dut.statistics_peak!==corpus[base+1002][9:0] ||
                            dut.statistics_status!==corpus[base+1003][3:0] || dut.statistics_tag!==tag)
                            $fatal(1,"Integrated statistic metadata mismatch");
                        for(integer i=0;i<9;i=i+1)
                            if($signed(dut.statistics_data[32*i +: 32])!==$signed(corpus[base+1004+i]))
                                $fatal(1,"Integrated statistic mismatch row=%0d index=%0d",row,i);
                    end
                    if(clock_count<1013 && out_valid) $fatal(1,"Incorrect pipeline latency");
                end
                if(statistics_seen!=1) $fatal(1,"Statistics transaction lost or repeated");
                check_result(row,bank);
                repeat(row%5+1) begin
                    @(posedge clk); #1;
                    check_result(row,bank);
                    if(cfg_ready || cfg_done || cfg_error || frame_ready || sample_ready)
                        $fatal(1,"Result stall permitted update/new frame");
                end
                @(negedge clk); cfg_valid=0; sample_valid=0; frame_valid=0;
                consume();
            end
        end
        $display("PASS: %0d raw waveform classifications across four banks, %0d integrated statistics, exact peaks/status/margins/labels; last-sample latency=1013 clocks",count*4,count*4*9);
        $finish;
    end
endmodule
