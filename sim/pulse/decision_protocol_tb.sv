`timescale 1ns/1ps
module decision_protocol_tb;
    `include "decision_driver.svh"
    integer sent, received, cycles, previous_accept, minimum_interval;

    task automatic expect_margin(input logic signed [43:0] margin,
                                 input logic signed [1:0] label);
        repeat (9) @(posedge clk);
        #1;
        if (!out_valid || out_margin !== margin || out_label !== label || out_status !== 0)
            $fatal(1,"Active coefficients were unexpectedly modified");
        deliver();
    endtask

    task automatic fill_staging(input logic signed [11:0] coefficient);
        command(0,0,0,0);
        for (integer i=0;i<9;i=i+1) command(1,i,coefficient,0);
    endtask

    // A held request is stable until acceptance; deterministic stalls exercise
    // both sides. Each accepted input and delivered output is counted exactly.
    task automatic stream(input logic stalled);
        sent=0; received=0; cycles=0; previous_accept=-100;
        minimum_interval=1000;
        while (received<100) begin
            @(negedge clk);
            out_ready = !stalled || (cycles%7>=2);
            if (!in_valid && sent<100 && (!stalled || cycles%5!=0)) in_valid=1;
            in_statistics=0; in_statistics[256 +: 32]=sent+1;
            in_status=0; in_tag=sent;
            @(posedge clk);
            if (out_valid && out_ready) begin
                if (out_tag !== received || out_margin !== received+1 ||
                    out_label !== 0 || out_status !== 0)
                    $fatal(1,"Stream lost/reordered/duplicated output %0d",received);
                received=received+1;
            end
            if (in_valid && in_ready) begin
                if (sent>0) begin
                    if (cycles-previous_accept<10) $fatal(1,"Illegal initiation interval");
                    if (!stalled && cycles-previous_accept!=10)
                        $fatal(1,"Continuous-ready stream missed its ten-clock schedule");
                    if (cycles-previous_accept<minimum_interval) minimum_interval=cycles-previous_accept;
                end
                previous_accept=cycles;
                sent=sent+1;
                #1; in_valid=0;
            end else #1;
            cycles=cycles+1;
            if (cycles>3000) $fatal(1,"Stream timeout");
        end
        if (sent!=100 || (!stalled && minimum_interval!=10)) $fatal(1,"Stream counts/schedule incorrect");
        in_valid=0; out_ready=0;
        repeat (12) begin
            @(posedge clk); #1;
            if (out_valid) $fatal(1,"Unexpected duplicate result");
        end
        $display("PASS: 100 ordered requests stalled=%0d minimum initiation interval=%0d clocks",stalled,minimum_interval);
    endtask

    initial begin
        reset_engine();
        command(1,0,1,1); command(2,0,0,1);
        if (configured || in_ready) $fatal(1,"Unconfigured engine ready");
        for (integer i=0;i<9;i=i+1) begin coefficients[i]=0; values[i]=0; end
        coefficients[8]=1; values[8]=5;
        load_bank();

        // Simultaneous valid input and configuration: config wins, no capture.
        in_statistics=0; in_statistics[256 +: 32]=5; in_status=0; in_valid=1;
        command(0,0,0,0);
        in_valid=0;
        if (dut.busy) $fatal(1,"Input defeated configuration priority");
        command(3,0,0,0);

        // Partial update, duplicate word, invalid index, abort and rollback.
        command(0,0,0,0); command(1,8,-1,0); command(1,8,-2,0);
        command(1,9,1,1); command(1,15,1,1); command(2,0,0,1);
        launch(0,1); expect_margin(5,0);
        command(3,0,0,0); command(1,0,0,1); command(2,0,0,1);

        // Every missing-word position must prevent activation.
        for (integer missing=0;missing<9;missing=missing+1) begin
            command(0,0,0,0);
            for (integer i=0;i<9;i=i+1)
                if (i!=missing) command(1,i,coefficients[i],0);
            command(2,0,0,1);
            launch(0,32'h100+missing); expect_margin(5,0);
            command(1,missing,coefficients[missing],0); command(2,0,0,0);
        end

        // Unsafe full-bank proof must reject, including abs(-2048).
        fill_staging(-2048); command(2,0,0,1);
        launch(0,2); expect_margin(5,0);
        // Repair the open stage, activate, then restore previous bank.
        for (integer i=0;i<8;i=i+1) command(1,i,0,0);
        command(1,8,-1,0); command(2,0,0,0);
        launch(0,3); expect_margin(-5,1);
        load_bank(); launch(0,4); expect_margin(5,0);
        // Positive extreme also unsafe, so this isn't just a signed-min check.
        fill_staging(2047); command(2,0,0,1); command(3,0,0,0);

        // Cross the width boundary by one coefficient count, then repair it.
        fill_staging(0);
        command(1,0,2047,0); command(1,1,2047,0); command(1,2,2038,0);
        command(2,0,0,1);
        command(1,2,2037,0); command(2,0,0,0);
        values[0]=1476372480; values[1]=1434430080; values[2]=1392487680;
        launch(0,32'h200); expect_margin(44'sd8794910244480,0);
        values[0]=0; values[1]=0; values[2]=0;
        load_bank();

        // Held configuration during work and result stall transfers only after
        // delivery. The old bank handles the entire in-flight request.
        launch(0,5);
        cfg_valid=1; cfg_opcode=0;
        repeat (9) begin
            if (cfg_ready) $fatal(1,"Config ready while computing");
            @(posedge clk); #1;
            if (cfg_done) $fatal(1,"In-flight config accepted");
        end
        repeat (3) begin
            @(posedge clk); #1;
            if (cfg_ready || cfg_done || !out_valid || out_margin!==44'sd5)
                $fatal(1,"Config interfered with held output");
        end
        deliver();
        if (!cfg_ready) $fatal(1,"Config never resumed after result delivery");
        @(posedge clk); #1;
        if (!cfg_done || cfg_error || !dut.staging_open) $fatal(1,"Held config not accepted");
        cfg_valid=0; command(3,0,0,0);

        // Reset discards both an executing request and an undelivered result.
        launch(0,6); repeat (4) @(posedge clk);
        reset_engine();
        repeat (12) begin @(posedge clk); #1; if(out_valid) $fatal(1,"Result survived reset"); end
        load_bank(); launch(0,7); repeat (9) @(posedge clk); #1;
        if (!out_valid) $fatal(1,"Missing pre-reset stalled result");
        reset_engine();
        if (in_ready || configured) $fatal(1,"Reset retained active coefficients");
        load_bank();
        // Reset must also discard a partially written staging bank.
        command(0,0,0,0); command(1,0,1,0);
        reset_engine(); command(2,0,0,1);
        load_bank();
        stream(0); stream(1);
        $display("PASS: configuration rejection/repair/abort/rollback, in-flight isolation and reset cancellation");
        $finish;
    end
endmodule
