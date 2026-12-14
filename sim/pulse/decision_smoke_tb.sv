`timescale 1ns/1ps
module decision_smoke_tb;
    `include "decision_driver.svh"
    initial begin
        reset_engine();
        if (in_ready) $fatal(1, "Unconfigured engine accepted input");
        for (integer i=0;i<9;i=i+1) begin
            coefficients[i] = 0; values[i] = 0;
        end
        coefficients[0] = -2; coefficients[8] = 3;
        values[0] = -7; values[8] = 5;
        load_bank();
        launch(0,32'h12345678);
        for (integer i=0;i<9;i=i+1) begin
            @(posedge clk); #1;
            if (i<8 && out_valid) $fatal(1, "Early result");
        end
        if (!out_valid || out_margin !== 44'sd29 || out_label !== 2'sd0 ||
            out_status !== 0 || out_tag !== 32'h12345678)
            $fatal(1, "Signed smoke calculation failed");
        repeat (3) begin
            @(posedge clk); #1;
            if (!out_valid || out_margin !== 44'sd29 || cfg_ready || in_ready)
                $fatal(1, "Pending result changed");
        end
        deliver();
        $display("PASS: signed decision, nine MAC clocks, captured inputs and stalled result");
        $finish;
    end
endmodule
