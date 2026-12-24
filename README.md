# Real-Time Side-Channel Attack Detection Circuit

A hardware/software co-designed anomaly detection system that monitors a target device running **AES-128** and flags power, clock, and timing anomalies indicative of an active physical or trace-collection attack.

## Repository Structure
- [THREAT_MODEL.md](THREAT_MODEL.md) — In-scope and explicit out-of-scope (undetectable) threats
- `sim/` — Phase 1 synthetic trace generator (`trace_generator.py`) and windowed feature extractor (`features.py`)
- `detection/` — Phase 2 two-tier detector (`detector.py`) and train/test evaluation (`evaluate.py`)
- `rtl/` — Phase 3 synthesizable Verilog RTL (`aes_monitor_top.v`) and self-checking testbench (`tb_aes_monitor.v`)
- `hardware/` — Phase 4 Bill of Materials (`BOM.md`) and AFE schematic + bring-up guide (`SCHEMATIC_AND_BRINGUP.md`)
- `dashboard/` — Phase 5 live telemetry dashboard (`server.py`)
- `notebooks/` — Evaluation notebook (`evaluation.ipynb`)
- `tests/` — Automated unit tests (`test_pipeline.py`)

## Architecture
1. **Sensing:** 0.5 $\Omega$ shunt resistor + INA240 current-sense amplifier + OPA350 voltage buffer + dual 12-bit 3 MSPS ADCs (`ADS7883`), plus a TLV3501 clock-glitch comparator and AES-128 cycle counter.
2. **Processing:** Windowed feature extraction (`vdd_mean`, `vdd_var`, `vdd_min/max`, `vdd_max_slope`, `idd_mean/var/peak/slope`, `clk_min/max`, `cycle_count`, `request_rate_hz`).
3. **Two-Tier Detection:**
   - **Tier 1 (Deterministic):** Sub-microsecond thresholds for voltage glitches, clock glitches, and out-of-window cycle counts.
   - **Tier 2 (Statistical / TinyML):** Standardized `LogisticRegression` trained on a separate training session to catch subtle power-path tampering and trace-collection bursts.
4. **Response:** `alert_line`, event code logging, and configurable countermeasures (`RATE_LIMIT`, `HALT_CRYPTO`, `ZEROIZE_KEY`).

## Evaluation Results (**SIMULATED**)
Evaluated on a held-out synthetic test session (`seed=999`, 1000 windows) separate from training (`seed=42`, 2000 windows):
- **False Positive Rate:** `0.0000` (0.0%)
- **Voltage Glitch:** Detection Rate `1.0000`, Mean Latency `0.50 µs`
- **Clock Glitch:** Detection Rate `1.0000`, Mean Latency `0.50 µs`
- **Timing Anomaly:** Detection Rate `1.0000`, Mean Latency `2.30 µs`
- **Trace Collection:** Detection Rate `1.0000`, Mean Latency `66.00 µs`
- **Power Tamper:** Detection Rate `1.0000`, Mean Latency `66.00 µs`

## Quick Start
```bash
python -m detection.evaluate
python -m unittest discover -s tests
python -m dashboard.server
```

## Limitations
- **Passive EM Probing & Non-Contact Side Channels:** Cannot be detected. Near-field EM probes, acoustic, optical, or upstream passive taps do not alter $V_{DD}$, $I_{DD}$, or $CLK$ at the monitor interface.
- **Simulation vs. Hardware:** All metrics above are **SIMULATED**. Physical benchtop measurements require assembling the AFE in `hardware/BOM.md` and testing on your own target board.
