`timescale 1ns/1ps
module statistics_tb;
    logic clk=0,reset=1;
    always #5 clk=~clk;
    logic frame_valid=0,frame_ready;
    logic [31:0] frame_tag=0;
    logic [1:0] frame_status=0;
    logic sample_valid=0,sample_ready;
    logic signed [15:0] sample_data=0;
    logic out_valid,out_ready=0;
    logic [287:0] out_statistics;
    logic [3:0] out_status;
    logic [9:0] out_peak;
    logic [31:0] out_tag;
    pulse_statistics dut (.*);
    logic [63:0] corpus [0:1021*1000-1];
    integer count,base;
    string frames_file;
    initial begin #50000000; $fatal(1,"Statistics watchdog expired"); end
    initial begin
        if (!$value$plusargs("FRAMES=%s",frames_file) || !$value$plusargs("COUNT=%d",count))
            $fatal(1,"Missing waveform arguments");
        if(count<1 || count>1000) $fatal(1,"Invalid frame count");
        $readmemh(frames_file,corpus,0,count*1021-1);
        repeat(2) @(posedge clk); #1; reset=0;
        for(integer row=0;row<count;row=row+1) begin
            base=row*1021;
            @(negedge clk);
            frame_tag=row; frame_status=corpus[base+1001][1:0]; frame_valid=1;
            #1; if(!frame_ready) $fatal(1,"Header not ready");
            @(posedge clk); #1;
            frame_valid=0; frame_tag=~row; frame_status=~frame_status;
            for(integer i=0;i<1001;i=i+1) begin
                @(negedge clk);
                sample_valid=0; sample_data=16'h7fff;
                if ((i+row)%29==0) begin
                    @(posedge clk); #1;
                    if(out_valid) $fatal(1,"Result during sample gap");
                    @(negedge clk);
                end
                sample_valid=1; sample_data=corpus[base+i][15:0];
                #1; if(!sample_ready || frame_ready) $fatal(1,"Capture handshake failed");
                @(posedge clk); #1;
                if(out_valid) $fatal(1,"Early statistics output");
            end
            sample_valid=1; sample_data=16'h8000; frame_valid=1;
            // Extra sample/header attempts during scan cannot alter this frame.
            for(integer clock_count=1;clock_count<=1003;clock_count=clock_count+1) begin
                if(sample_ready || frame_ready) $fatal(1,"Busy extractor accepted input");
                @(posedge clk); #1;
                if(clock_count<1003 && out_valid) $fatal(1,"Incorrect statistic latency");
            end
            if(!out_valid || out_peak!==corpus[base+1002][9:0] ||
                out_status!==corpus[base+1003][3:0] || out_tag!==row)
                $fatal(1,"Peak/status/tag mismatch frame=%0d peak=%0d status=%0d",row,out_peak,out_status);
            for(integer i=0;i<9;i=i+1)
                if($signed(out_statistics[32*i +: 32])!==$signed(corpus[base+1004+i]))
                    $fatal(1,"Statistic mismatch frame=%0d statistic=%0d got=%0d expected=%0d",
                           row,i,$signed(out_statistics[32*i +: 32]),$signed(corpus[base+1004+i]));
            repeat(row%5+1) begin
                @(posedge clk); #1;
                if(!out_valid || sample_ready || frame_ready || out_tag!==row ||
                   out_status!==corpus[base+1003][3:0] || out_peak!==corpus[base+1002][9:0])
                    $fatal(1,"Held metadata changed");
                for(integer i=0;i<9;i=i+1)
                    if($signed(out_statistics[32*i +: 32])!==$signed(corpus[base+1004+i]))
                        $fatal(1,"Held statistics changed");
            end
            @(negedge clk); sample_valid=0; frame_valid=0; out_ready=1;
            @(posedge clk); #1;
            if(out_valid || !frame_ready || sample_ready) $fatal(1,"Extractor did not return idle");
            out_ready=0;
        end
        $display("PASS: %0d raw frames, %0d exact statistics, peak/status/tag, gaps and stalls; last-sample latency=1003 clocks",count,count*9);
        $finish;
    end
endmodule
