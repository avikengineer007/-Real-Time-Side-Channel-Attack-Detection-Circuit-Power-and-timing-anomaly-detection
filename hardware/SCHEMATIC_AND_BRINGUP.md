# Hardware Schematic & Bring-Up Guide

> **Safety & Scope Notice:** Perform all hardware bring-up and fault-injection testing **exclusively on your own target board** in a controlled lab environment.

## 1. Analog Front-End (AFE) Schematic

```text
  Target Supply (3.3V)
         │
         ├───[ R_SHUNT (0.5 Ω) ]───┬──► Target MCU/FPGA VDD
         │                         │
         │  ┌──────────────────┐   │
         ├──┤ IN+     INA240   ├───┘
         │  │         (U1)     ├───► V_IDD_AMP ──► ADS7883 (U3) ──► SPI_IDD ──► Monitor Core (U6)
         │  └──────────────────┘
         │
         │  ┌──────────────────┐
         └──┤ +       OPA350   ├───► V_VDD_BUF ──► ADS7883 (U4) ──► SPI_VDD ──► Monitor Core (U6)
            │         (U2)     │
            └──────────────────┘

  Target CLK ──► [ TLV3501 Comparator (U5) ] ──► clk_glitch_in ──► Monitor Core (U6)
  Target AES_START / AES_DONE GPIO ──────────────────────────────► Monitor Core (U6)
```

## 2. Netlist Summary
- `NET_VDD_RAW` $\rightarrow$ `R_SHUNT:1`, `U1:IN+`, `U2:IN+`
- `NET_VDD_TARGET` $\rightarrow$ `R_SHUNT:2`, `U1:IN-`, Target `VDD` pin
- `NET_IDD_SENSE` $\rightarrow$ `U1:OUT` $\rightarrow$ `U3:VIN`
- `NET_VDD_SENSE` $\rightarrow$ `U2:OUT` $\rightarrow$ `U4:VIN`
- `U3/U4` SPI (`SCLK`, `CS_N`, `SDO`) $\rightarrow$ `U6` (FPGA/MCU)
- `U6` Outputs: `alert_line`, `rate_limit_en`, `halt_crypto`, `zeroize_key` $\rightarrow$ Target control / LED / Logic Analyzer

## 3. Bring-Up Procedure (Own Target Board Only)
1. **Power-Off Continuity & Short Check:** Verify no shorts between `NET_VDD_RAW`, `NET_VDD_TARGET`, and `GND`. Verify `R_SHUNT` measures ~0.5 $\Omega$.
2. **AFE Bench Test (Target Disconnected):** Apply 3.3 V to `NET_VDD_RAW`. Confirm `U2:OUT` = 3.30 V and `U1:OUT` $\approx$ 0 V (or mid-rail if biased).
3. **Target Idle Baseline:** Connect your own target board. Measure `U1:OUT` with an oscilloscope to confirm baseline $I_{DD}$ matches expected idle current.
4. **AES-128 Normal Operation:** Trigger AES-128 on your target board. Capture `AES_START`, `AES_DONE`, and `U1:OUT` to verify deterministic cycle count and round-ripple visibility.
5. **Closed-Loop Detector Verification:** Program `rtl/aes_monitor_top.v` onto `U6`, confirm `alert_line` stays LOW during normal AES-128 runs, and verify `alert_line` asserts when injecting a controlled test anomaly.
