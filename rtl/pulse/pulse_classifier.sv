`timescale 1ns/1ps
// One-frame-at-a-time waveform -> exact statistics -> frozen-format decision.
module pulse_classifier (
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
    output logic signed [43:0] out_margin,
    output logic signed [1:0] out_label,
    output logic [7:0] out_status,
    output logic [31:0] out_tag,
    output logic [9:0] out_peak,
    input logic cfg_valid,
    output logic cfg_ready,
    input logic [1:0] cfg_opcode,
    input logic [3:0] cfg_index,
    input logic signed [11:0] cfg_coefficient,
    output logic cfg_done,
    output logic cfg_error,
    output logic configured
);
    logic transaction_busy;
    logic extractor_ready, extractor_sample_ready;
    logic statistics_valid, statistics_ready;
    logic [287:0] statistics_data;
    logic [3:0] statistics_status;
    logic [31:0] statistics_tag;
    logic [9:0] statistics_peak;
    logic decision_cfg_ready;

    assign frame_ready = !reset && !transaction_busy && configured &&
                         !cfg_valid && extractor_ready;
    assign sample_ready = !reset && transaction_busy && extractor_sample_ready;
    assign cfg_ready = !reset && !transaction_busy && decision_cfg_ready;

    pulse_statistics extractor (
        .clk(clk), .reset(reset),
        .frame_valid(frame_valid && frame_ready), .frame_ready(extractor_ready),
        .frame_tag(frame_tag), .frame_status(frame_status),
        .sample_valid(sample_valid && transaction_busy),
        .sample_ready(extractor_sample_ready), .sample_data(sample_data),
        .out_valid(statistics_valid), .out_ready(statistics_ready),
        .out_statistics(statistics_data), .out_status(statistics_status),
        .out_peak(statistics_peak), .out_tag(statistics_tag)
    );

    pulse_decision decision (
        .clk(clk), .reset(reset), .in_valid(statistics_valid), .in_ready(statistics_ready),
        .in_statistics(statistics_data), .in_status(statistics_status), .in_tag(statistics_tag),
        .out_valid(out_valid), .out_ready(out_ready), .out_margin(out_margin),
        .out_label(out_label), .out_status(out_status), .out_tag(out_tag),
        .cfg_valid(cfg_valid && !transaction_busy), .cfg_ready(decision_cfg_ready),
        .cfg_opcode(cfg_opcode), .cfg_index(cfg_index), .cfg_coefficient(cfg_coefficient),
        .cfg_done(cfg_done), .cfg_error(cfg_error), .configured(configured)
    );

    always_ff @(posedge clk) begin
        if (reset) begin transaction_busy<=0; out_peak<=0; end
        else begin
            if (frame_valid && frame_ready) transaction_busy<=1;
            if (out_valid && out_ready) transaction_busy<=0;
            if (statistics_valid && statistics_ready) out_peak<=statistics_peak;
        end
    end
endmodule
