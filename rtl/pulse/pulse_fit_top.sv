`timescale 1ns/1ps
// Analysis harness only: register every data/control boundary and route an
// explicit BUFG clock. Extra handshake latency is not a deployable controller.
module pulse_fit_top (
    input logic clk, reset, frame_valid,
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
    output logic cfg_done, cfg_error, configured
);
    wire core_clk;
    BUFG clock_buffer (.I(clk),.O(core_clk));
    logic reset_q, frame_valid_q, sample_valid_q, out_ready_q, cfg_valid_q;
    logic [31:0] frame_tag_q;
    logic [1:0] frame_status_q, cfg_opcode_q;
    logic signed [15:0] sample_data_q;
    logic [3:0] cfg_index_q;
    logic signed [11:0] cfg_coefficient_q;
    wire frame_ready_d, sample_ready_d, out_valid_d, cfg_ready_d;
    wire signed [43:0] out_margin_d;
    wire signed [1:0] out_label_d;
    wire [7:0] out_status_d;
    wire [31:0] out_tag_d;
    wire [9:0] out_peak_d;
    wire cfg_done_d, cfg_error_d, configured_d;

    always_ff @(posedge core_clk) begin
        reset_q<=reset; frame_valid_q<=frame_valid;
        frame_tag_q<=frame_tag; frame_status_q<=frame_status;
        sample_valid_q<=sample_valid; sample_data_q<=sample_data;
        out_ready_q<=out_ready;
        cfg_valid_q<=cfg_valid; cfg_opcode_q<=cfg_opcode;
        cfg_index_q<=cfg_index; cfg_coefficient_q<=cfg_coefficient;
        frame_ready<=frame_ready_d; sample_ready<=sample_ready_d;
        out_valid<=out_valid_d; out_margin<=out_margin_d; out_label<=out_label_d;
        out_status<=out_status_d; out_tag<=out_tag_d; out_peak<=out_peak_d;
        cfg_ready<=cfg_ready_d; cfg_done<=cfg_done_d; cfg_error<=cfg_error_d;
        configured<=configured_d;
    end

    pulse_classifier core (
        .clk(core_clk), .reset(reset_q),
        .frame_valid(frame_valid_q),.frame_ready(frame_ready_d),
        .frame_tag(frame_tag_q),.frame_status(frame_status_q),
        .sample_valid(sample_valid_q),.sample_ready(sample_ready_d),.sample_data(sample_data_q),
        .out_valid(out_valid_d),.out_ready(out_ready_q),.out_margin(out_margin_d),
        .out_label(out_label_d),.out_status(out_status_d),.out_tag(out_tag_d),.out_peak(out_peak_d),
        .cfg_valid(cfg_valid_q),.cfg_ready(cfg_ready_d),.cfg_opcode(cfg_opcode_q),
        .cfg_index(cfg_index_q),.cfg_coefficient(cfg_coefficient_q),
        .cfg_done(cfg_done_d),.cfg_error(cfg_error_d),.configured(configured_d)
    );
endmodule
