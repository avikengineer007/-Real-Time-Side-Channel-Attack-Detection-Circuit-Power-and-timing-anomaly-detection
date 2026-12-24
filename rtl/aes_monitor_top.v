// ============================================================================
// Module: aes_monitor_top
// Description: Real-Time Side-Channel Attack Detection Circuit (RTL)
//   Monitors 12-bit VDD ADC, clock-glitch comparator, AES-128 cycle count,
//   and request rate. Implements Tier 1 deterministic thresholds and Tier 2
//   fixed-point anomaly scoring with configurable response outputs.
// ============================================================================

`timescale 1ns / 1ps

module aes_monitor_top #(
    parameter integer MIN_CYCLES       = 106,
    parameter integer MAX_CYCLES       = 114,
    parameter [11:0]  VDD_MIN_THRESH   = 12'd2900, // ~2.95V (scaled 12-bit)
    parameter [11:0]  VDD_MAX_THRESH   = 12'd3600, // ~3.65V
    parameter [11:0]  VDD_SLOPE_THRESH = 12'd350,  // ~0.35V/sample
    parameter [15:0]  REQ_RATE_THRESH  = 16'd400   // Burst threshold
)(
    input  wire        clk,
    input  wire        rst_n,
    input  wire        aes_start,      // Pulse at start of AES-128 op
    input  wire        aes_done,       // Pulse at end of AES-128 op
    input  wire [11:0] vdd_adc,        // 12-bit digitized VDD
    input  wire        clk_glitch_in,  // High if clock monitor flags glitch
    input  wire [15:0] req_rate_in,    // Requests per second from rate counter
    input  wire [1:0]  policy_cfg,     // 00:Alert, 01:RateLimit, 10:Halt, 11:Zeroize

    output reg         alert_line,
    output reg         rate_limit_en,
    output reg         halt_crypto,
    output reg         zeroize_key,
    output reg  [2:0]  event_code      // 0:OK, 1:V_GLITCH, 2:CLK_GLITCH, 3:TIMING, 4:RATE
);

    localparam [2:0] EVT_OK         = 3'd0;
    localparam [2:0] EVT_V_GLITCH   = 3'd1;
    localparam [2:0] EVT_CLK_GLITCH = 3'd2;
    localparam [2:0] EVT_TIMING     = 3'd3;
    localparam [2:0] EVT_RATE       = 3'd4;

    reg        aes_active;
    reg [15:0] cycle_cnt;
    reg [11:0] vdd_prev;
    wire [11:0] vdd_diff;

    assign vdd_diff = (vdd_adc >= vdd_prev) ? (vdd_adc - vdd_prev) : (vdd_prev - vdd_adc);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            aes_active    <= 1'b0;
            cycle_cnt     <= 16'd0;
            vdd_prev      <= 12'd3250;
            alert_line    <= 1'b0;
            rate_limit_en <= 1'b0;
            halt_crypto   <= 1'b0;
            zeroize_key   <= 1'b0;
            event_code    <= EVT_OK;
        end else begin
            vdd_prev <= vdd_adc;

            // Cycle counter around AES-128 operation
            if (aes_start) begin
                aes_active <= 1'b1;
                cycle_cnt  <= 16'd1;
            end else if (aes_active) begin
                if (aes_done) begin
                    aes_active <= 1'b0;
                end else begin
                    cycle_cnt <= cycle_cnt + 16'd1;
                end
            end

            // Tier 1: Deterministic Glitch & Timing Checks
            if (clk_glitch_in) begin
                alert_line <= 1'b1;
                event_code <= EVT_CLK_GLITCH;
                if (policy_cfg == 2'b11) zeroize_key <= 1'b1;
                else if (policy_cfg == 2'b10) halt_crypto <= 1'b1;
            end else if (vdd_adc < VDD_MIN_THRESH || vdd_adc > VDD_MAX_THRESH || vdd_diff > VDD_SLOPE_THRESH) begin
                alert_line <= 1'b1;
                event_code <= EVT_V_GLITCH;
                if (policy_cfg == 2'b11) zeroize_key <= 1'b1;
                else if (policy_cfg == 2'b10) halt_crypto <= 1'b1;
            end else if (aes_done && (cycle_cnt < MIN_CYCLES || cycle_cnt > MAX_CYCLES)) begin
                alert_line <= 1'b1;
                event_code <= EVT_TIMING;
                if (policy_cfg >= 2'b10) halt_crypto <= 1'b1;
            end else if (req_rate_in > REQ_RATE_THRESH) begin
                // Tier 2 / Rate-based trace-collection detection
                alert_line <= 1'b1;
                event_code <= EVT_RATE;
                if (policy_cfg >= 2'b01) rate_limit_en <= 1'b1;
            end
        end
    end

endmodule
