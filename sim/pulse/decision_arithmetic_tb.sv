`timescale 1ns/1ps
module decision_arithmetic_tb;
    `include "decision_driver.svh"
    localparam integer WORDS = 31;
    localparam integer MAX_CASES = 10000;
    logic [63:0] corpus [0:MAX_CASES*WORDS-1];
    string cases_file;
    integer count, base;
    initial begin
        if (!$value$plusargs("CASES=%s",cases_file) ||
            !$value$plusargs("COUNT=%d",count)) $fatal(1,"Missing case arguments");
        if (count<1 || count>MAX_CASES) $fatal(1,"Invalid case count");
        $readmemh(cases_file,corpus,0,count*WORDS-1);
        reset_engine();
        for (integer row=0;row<count;row=row+1) begin
            base = row*WORDS;
            for (integer i=0;i<9;i=i+1) begin
                coefficients[i] = corpus[base+i][11:0];
                values[i] = corpus[base+9+i][31:0];
            end
            load_bank();
            launch(corpus[base+18][3:0],row);
            // Try both input and config while busy; neither may transfer.
            in_valid = 1; cfg_valid = 1; cfg_opcode = 2;
            for (integer i=0;i<9;i=i+1) begin
                if (in_ready || cfg_ready) $fatal(1,"Busy engine accepted work");
                @(posedge clk); #1;
                if ($signed(dut.accumulator) !== $signed(corpus[base+22+i]))
                    $fatal(1,"Partial sum mismatch case=%0d tap=%0d got=%0d expected=%0d",
                           row,i,$signed(dut.accumulator),$signed(corpus[base+22+i]));
                if (cfg_done || cfg_error) $fatal(1,"Blocked config command responded");
                if (i<8 && out_valid) $fatal(1,"Early result case=%0d",row);
            end
            if (!out_valid || $signed(out_margin) !== $signed(corpus[base+20]) ||
                $signed(out_label) !== $signed(corpus[base+21]) ||
                out_status !== corpus[base+19][7:0] || out_tag !== row)
                $fatal(1,"Decision mismatch case=%0d",row);
            repeat (row%5+1) begin
                @(posedge clk); #1;
                if (!out_valid || $signed(out_margin) !== $signed(corpus[base+20]) ||
                    $signed(out_label) !== $signed(corpus[base+21]) ||
                    out_status !== corpus[base+19][7:0] || out_tag !== row ||
                    cfg_ready || in_ready || cfg_done || cfg_error)
                    $fatal(1,"Stalled result changed case=%0d",row);
            end
            in_valid = 0; cfg_valid = 0;
            deliver();
        end
        $display("PASS: %0d decisions, %0d exact partial sums, latency=9 MAC clocks, input/config stalls and output stability",count,count*9);
        $finish;
    end
endmodule
