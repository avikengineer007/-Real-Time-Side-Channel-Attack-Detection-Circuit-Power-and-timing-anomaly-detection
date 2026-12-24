# Bill of Materials (BOM) — Side-Channel Attack Detection Circuit

| RefDes | Subsystem | Component / Part Number | Key Specification | Qty | Est. Unit Cost (USD) |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `R_SHUNT` | Current Sensing | Vishay WSLP0805R5000FEA | 0.5 $\Omega$, 1%, 0.5W, low-inductance metal strip | 1 | \$0.60 |
| `U1` | Current Amplifier | TI INA240A2DR | 400 kHz BW, 50 V/V gain, enhanced PWM/glitch rejection | 1 | \$3.20 |
| `U2` | Voltage Buffer | TI OPA350UA | 38 MHz GBW, rail-to-rail, buffers $V_{DD}$ to ADC | 1 | \$2.80 |
| `U3`, `U4` | High-Speed ADC | TI ADS7883SBDBVR (2x) | 12-bit, 3 MSPS, SPI interface (one for $I_{DD}$, one for $V_{DD}$) | 2 | \$4.50 |
| `U5` | Clock Monitor | TI TLV3501AIDBVR | 4.5 ns propagation delay comparator for clock glitching | 1 | \$2.10 |
| `U6` | Processing Core | Lattice iCE40UP5K-B-EVN (or STM32H743ZI) | 5280 LUTs, 120 kbit SPRAM, 8 DSPs (or 480 MHz Cortex-M7) | 1 | \$30–\$50 |
| `C1`–`C6` | Decoupling | 100 nF + 10 µF X7R MLCCs | 0603/0805, low-ESR power filtering | 6 | \$0.15 |
| `J1`–`J4` | Connectors | SMA edge-launch + 2.54 mm headers | Clean $V_{DD}$/$CLK$ tap & logic analyzer probes | 4 | \$1.50 |
