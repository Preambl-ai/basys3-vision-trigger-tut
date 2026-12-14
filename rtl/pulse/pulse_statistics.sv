`timescale 1ns/1ps
// Exact M3 preprocessing of a fixed 1001-word frame. No floating conversion.
module pulse_statistics (
    input logic clk,
    input logic reset,
    input logic frame_valid,
    output logic frame_ready,
    input logic [31:0] frame_tag,
    input logic [1:0] frame_status,
    input logic sample_valid,
    output logic sample_ready,
    input logic signed [15:0] sample_data,
    output logic out_valid,
    input logic out_ready,
    output logic [287:0] out_statistics,
    output logic [3:0] out_status,
    output logic [9:0] out_peak,
    output logic [31:0] out_tag
);
    typedef enum logic [2:0] {IDLE, CAPTURE, SCAN, CORRECT, HOLD} state_t;
    state_t state;
    (* ram_style = "block" *) logic signed [15:0] samples [0:1000];
    logic [9:0] capture_count, peak_index;
    logic signed [15:0] peak_value, read_data;
    logic [10:0] issue_count;
    logic [9:0] read_position;
    logic read_pending;
    logic signed [31:0] baseline_sum;
    logic signed [31:0] raw_sums [0:8];
    logic signed [63:0] corrected [0:8];
    logic [1:0] host_status;
    logic [31:0] tag;
    logic [3:0] final_status;

    function automatic integer first_index(input integer statistic, input integer peak);
        case (statistic)
            0: first_index=peak+5;
            1: first_index=peak+10;
            2: first_index=peak+15;
            3: first_index=peak+20;
            4: first_index=peak+27;
            5: first_index=peak+40;
            6,8: first_index=peak-10;
            7: first_index=peak;
            default: first_index=0;
        endcase
    endfunction

    function automatic integer last_index(input integer statistic, input integer peak);
        if (statistic==6 || statistic==7) last_index=peak;
        else last_index=peak+180;
    endfunction

    function automatic logic signed [63:0] window_length(input integer statistic);
        case (statistic)
            0: window_length=176;
            1: window_length=171;
            2: window_length=166;
            3: window_length=161;
            4: window_length=154;
            5: window_length=141;
            6: window_length=11;
            7: window_length=1;
            8: window_length=191;
            default: window_length=0;
        endcase
    endfunction

    assign frame_ready = !reset && state==IDLE;
    assign sample_ready = !reset && state==CAPTURE;

    // Synchronous read, with the returned address retained alongside its data.
    // No reset of the array: all 1001 locations are overwritten before scanning.
    always_ff @(posedge clk) begin
        if (!reset && state==CAPTURE && sample_valid && sample_ready)
            samples[capture_count] <= sample_data;
        if (!reset && state==SCAN && issue_count<1001) begin
            read_data <= samples[issue_count[9:0]];
            read_position <= issue_count[9:0];
        end
    end

    always_comb begin
        for (integer i=0;i<9;i=i+1)
            corrected[i] = $signed(raw_sums[i])*64'sd128 -
                           $signed(baseline_sum)*window_length(i);
        final_status = {2'd0,host_status};
        if (peak_index<138 || peak_index>820) final_status = final_status | 4'd4;
        if (corrected[8]<=0) final_status = final_status | 4'd8;
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            state<=IDLE;
            capture_count<=0; peak_index<=0; peak_value<=-16'sd32768;
            issue_count<=0; read_pending<=0; baseline_sum<=0;
            host_status<=0; tag<=0;
            out_valid<=0; out_statistics<=0; out_status<=0; out_peak<=0; out_tag<=0;
            for (integer i=0;i<9;i=i+1) raw_sums[i]<=0;
        end else begin
            case (state)
                IDLE: if (frame_valid && frame_ready) begin
                    capture_count<=0; peak_index<=0; peak_value<=-16'sd32768;
                    baseline_sum<=0; issue_count<=0; read_pending<=0;
                    host_status<=frame_status; tag<=frame_tag;
                    for (integer i=0;i<9;i=i+1) raw_sums[i]<=0;
                    state<=CAPTURE;
                end
                CAPTURE: if (sample_valid && sample_ready) begin
                    if (capture_count<128) baseline_sum<=baseline_sum+$signed(sample_data);
                    if (capture_count==0 || sample_data>peak_value) begin
                        peak_value<=sample_data;
                        peak_index<=capture_count;
                    end
                    if (capture_count==1000) state<=SCAN;
                    else capture_count<=capture_count+1'b1;
                end
                SCAN: begin
                    if (issue_count<1001) begin
                        issue_count<=issue_count+1'b1;
                        read_pending<=1;
                    end else read_pending<=0;
                    if (read_pending) begin
                        for (integer i=0;i<9;i=i+1)
                            if (int'({1'b0,read_position})>=first_index(i,int'({1'b0,peak_index})) &&
                                int'({1'b0,read_position})<=last_index(i,int'({1'b0,peak_index})))
                                raw_sums[i]<=raw_sums[i]+$signed(read_data);
                        if (read_position==1000) state<=CORRECT;
                    end
                end
                CORRECT: begin
                    for (integer i=0;i<9;i=i+1)
                        out_statistics[32*i +: 32] <= (final_status!=0) ? 32'd0 : corrected[i][31:0];
                    out_status<=final_status; out_peak<=peak_index; out_tag<=tag;
                    out_valid<=1; state<=HOLD;
                end
                HOLD: if (out_valid && out_ready) begin out_valid<=0; state<=IDLE; end
                default: state<=IDLE;
            endcase
        end
    end
endmodule
