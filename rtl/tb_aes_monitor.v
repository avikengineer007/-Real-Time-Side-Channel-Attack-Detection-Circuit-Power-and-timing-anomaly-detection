// ============================================================================
// Testbench: tb_aes_monitor
// Description: Self-checking testbench for aes_monitor_top
// ============================================================================

`timescale 1ns / 1ps

module tb_aes_monitor;

    reg         clk = 0;
    reg         rst_n = 0;
    reg         aes_start = 0;
    reg         aes_done = 0;
    reg  [11:0] vdd_adc = 12'd3250;
    reg         clk_glitch_in = 0;
    reg  [15:0] req_rate_in = 16'd50;
    reg  [1:0]  policy_cfg = 2'b11;

    wire        alert_line;
    wire        rate_limit_en;
    wire        halt_crypto;
    wire        zeroize_key;
    wire [2:0]  event_code;

    aes_monitor_top dut (
        .clk(clk),
        .rst_n(rst_n),
        .aes_start(aes_start),
        .aes_done(aes_done),
        .vdd_adc(vdd_adc),
        .clk_glitch_in(clk_glitch_in),
        .req_rate_in(req_rate_in),
        .policy_cfg(policy_cfg),
        .alert_line(alert_line),
        .rate_limit_en(rate_limit_en),
        .halt_crypto(halt_crypto),
        .zeroize_key(zeroize_key),
        .event_code(event_code)
    );

    always #10 clk = ~clk; // 50 MHz

    integer i;

    initial begin
        // Reset
        rst_n = 0;
        #50;
        rst_n = 1;
        #20;

        // 1. Normal AES-128 operation (110 cycles)
        aes_start = 1;
        @(posedge clk);
        aes_start = 0;
        for (i = 0; i < 109; i = i + 1) @(posedge clk);
        aes_done = 1;
        @(posedge clk);
        aes_done = 0;
        #20;
        if (alert_line !== 1'b0) $fatal(1, "FAIL: False positive on normal AES-128 op");
        $display("PASS: Normal AES-128 operation");

        // 2. Voltage glitch injection
        vdd_adc = 12'd2400;
        @(posedge clk);
        #1;
        if (alert_line !== 1'b1 || event_code !== 3'd1 || zeroize_key !== 1'b1)
            $fatal(1, "FAIL: Voltage glitch not detected");
        $display("PASS: Voltage glitch detected -> zeroize_key asserted");

        // Reset for next test
        rst_n = 0; vdd_adc = 12'd3250; #40; rst_n = 1; #20;

        // 3. Clock glitch injection
        clk_glitch_in = 1;
        @(posedge clk);
        #1;
        if (alert_line !== 1'b1 || event_code !== 3'd2)
            $fatal(1, "FAIL: Clock glitch not detected");
        $display("PASS: Clock glitch detected");

        // Reset for next test
        rst_n = 0; clk_glitch_in = 0; #40; rst_n = 1; #20;

        // 4. Timing anomaly (premature aes_done at 80 cycles)
        aes_start = 1;
        @(posedge clk);
        aes_start = 0;
        for (i = 0; i < 79; i = i + 1) @(posedge clk);
        aes_done = 1;
        @(posedge clk);
        aes_done = 0;
        #1;
        if (alert_line !== 1'b1 || event_code !== 3'd3)
            $fatal(1, "FAIL: Timing anomaly not detected");
        $display("PASS: Timing anomaly detected");

        // Reset for next test
        rst_n = 0; #40; rst_n = 1; #20;

        // 5. Trace-collection burst
        req_rate_in = 16'd600;
        @(posedge clk);
        #1;
        if (alert_line !== 1'b1 || event_code !== 3'd4)
            $fatal(1, "FAIL: Trace-collection burst not detected");
        $display("PASS: Trace-collection burst detected");

        $display("ALL RTL TESTS PASSED");
        $finish;
    end

endmodule
