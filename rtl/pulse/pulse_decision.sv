`timescale 1ns/1ps
// Fixed M3 statistics-to-decision subsystem. See decision-engine-contract.md.
module pulse_decision (
    input  logic clk,
    input  logic reset,
    input  logic in_valid,
    output logic in_ready,
    input  logic [287:0] in_statistics,
    input  logic [3:0] in_status,
    input  logic [31:0] in_tag,
    output logic out_valid,
    input  logic out_ready,
    output logic signed [43:0] out_margin,
    output logic signed [1:0] out_label,
    output logic [7:0] out_status,
    output logic [31:0] out_tag,
    input  logic cfg_valid,
    output logic cfg_ready,
    input  logic [1:0] cfg_opcode,
    input  logic [3:0] cfg_index,
    input  logic signed [11:0] cfg_coefficient,
    output logic cfg_done,
    output logic cfg_error,
    output logic configured
);
    logic signed [11:0] active [0:8];
    logic signed [11:0] staging [0:8];
    logic signed [31:0] statistics [0:8];
    logic [8:0] written;
    logic staging_open, busy;
    logic [3:0] tap;
    logic [7:0] request_status;
    logic [31:0] request_tag;
    logic signed [43:0] accumulator, product, next_sum;
    logic malformed;
    logic [63:0] staging_bound;

    // Entire supported code-range bounds from pulse.integer_input.
    function automatic logic [31:0] statistic_bound(input integer index);
        case (index)
            0: statistic_bound = 32'd1476372480;
            1: statistic_bound = 32'd1434430080;
            2: statistic_bound = 32'd1392487680;
            3: statistic_bound = 32'd1350545280;
            4: statistic_bound = 32'd1291825920;
            5: statistic_bound = 32'd1182775680;
            6: statistic_bound = 32'd92273280;
            7: statistic_bound = 32'd8388480;
            8: statistic_bound = 32'd1602199680;
            default: statistic_bound = 0;
        endcase
    endfunction

    function automatic logic [63:0] magnitude(input logic signed [11:0] value);
        logic signed [12:0] wide;
        begin
            wide = {value[11], value};
            if (wide < 0) magnitude = {51'd0, $unsigned(-wide)};
            else magnitude = {51'd0, $unsigned(wide)};
        end
    endfunction

    // No combinational dependence from in_ready back into configuration ready.
    assign cfg_ready = !reset && !busy && !out_valid;
    assign in_ready = !reset && configured && !busy &&
                      (!out_valid || out_ready) && !cfg_valid;

    always_comb begin
        malformed = 1'b0;
        staging_bound = 64'd0;
        for (integer i = 0; i < 9; i = i + 1) begin
            if ($signed(in_statistics[32*i +: 32]) > $signed(statistic_bound(i)) ||
                $signed(in_statistics[32*i +: 32]) < -$signed(statistic_bound(i)))
                malformed = 1'b1;
            if (in_status != 0 && in_statistics[32*i +: 32] != 0)
                malformed = 1'b1;
            staging_bound = staging_bound + magnitude(staging[i]) *
                            {32'd0, statistic_bound(i)};
        end
        if (in_status == 0 && $signed(in_statistics[256 +: 32]) <= 0)
            malformed = 1'b1;
    end

    // Explicit signed operands and full 32+12-bit product. Activation bounds
    // every intermediate sum before this fixed-width arithmetic can execute.
    always_comb begin
        product = statistics[tap] * active[tap];
        next_sum = accumulator + product;
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            configured <= 0;
            staging_open <= 0;
            written <= 0;
            busy <= 0;
            tap <= 0;
            accumulator <= 0;
            request_status <= 0;
            request_tag <= 0;
            out_valid <= 0;
            out_margin <= 0;
            out_label <= -2'sd1;
            out_status <= 0;
            out_tag <= 0;
            cfg_done <= 0;
            cfg_error <= 0;
            for (integer i = 0; i < 9; i = i + 1) begin
                active[i] <= 0;
                staging[i] <= 0;
                statistics[i] <= 0;
            end
        end else begin
            cfg_done <= 0;
            cfg_error <= 0;
            if (out_valid && out_ready) out_valid <= 0;

            if (cfg_valid && cfg_ready) begin
                cfg_done <= 1;
                case (cfg_opcode)
                    2'd0: begin
                        written <= 0;
                        staging_open <= 1;
                        for (integer i = 0; i < 9; i = i + 1) staging[i] <= 0;
                    end
                    2'd1: begin
                        if (!staging_open || cfg_index > 8) cfg_error <= 1;
                        else begin
                            staging[cfg_index] <= cfg_coefficient;
                            written[cfg_index] <= 1;
                        end
                    end
                    2'd2: begin
                        if (!staging_open || written != 9'h1ff ||
                            staging_bound > 64'd8796093022207) cfg_error <= 1;
                        else begin
                            for (integer i = 0; i < 9; i = i + 1)
                                active[i] <= staging[i];
                            configured <= 1;
                            staging_open <= 0;
                        end
                    end
                    2'd3: begin
                        staging_open <= 0;
                        written <= 0;
                    end
                endcase
            end

            if (in_valid && in_ready) begin
                for (integer i = 0; i < 9; i = i + 1)
                    statistics[i] <= (malformed || in_status != 0) ? 32'sd0 :
                                     $signed(in_statistics[32*i +: 32]);
                request_status <= {3'd0, malformed, in_status};
                request_tag <= in_tag;
                accumulator <= 0;
                tap <= 0;
                busy <= 1;
            end else if (busy) begin
                accumulator <= next_sum;
                if (tap == 8) begin
                    busy <= 0;
                    out_valid <= 1;
                    out_margin <= next_sum;
                    out_label <= (request_status != 0) ? -2'sd1 :
                                 ((next_sum >= 0) ? 2'sd0 : 2'sd1);
                    out_status <= request_status;
                    out_tag <= request_tag;
                end else tap <= tap + 1'b1;
            end
        end
    end
endmodule
