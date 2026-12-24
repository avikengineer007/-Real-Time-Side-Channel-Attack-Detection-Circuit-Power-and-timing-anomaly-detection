"""
Synthetic Power, Clock, and Timing Trace Generator for AES-128 Side-Channel Monitoring.

Generates realistic normal AES-128 operation traces and 5 in-scope attack classes:
1. voltage_glitch: Sudden under-voltage / over-voltage transient on VDD
2. clock_glitch: Abrupt clock frequency spike / narrow pulse
3. trace_collection: Abnormally repeated or high-rate encryption requests
4. timing_anomaly: AES-128 cycle count outside expected deterministic window
5. power_tamper: Inserted shunt / probe shifting baseline VDD and IDD

All outputs are labeled SIMULATED.
"""

from dataclasses import dataclass
from typing import List, Tuple
import numpy as np


@dataclass
class TraceWindow:
    """Represents one monitored AES-128 operation window."""
    vdd: np.ndarray          # Supply voltage (V), sampled at fs_hz
    idd: np.ndarray          # Supply current (mA), sampled at fs_hz
    clk_freq_mhz: np.ndarray # Instantaneous clock frequency (MHz)
    cycle_count: int         # Measured clock cycles for the AES-128 operation
    request_rate_hz: float   # Recent encryption request rate (req/s)
    label: str               # 'normal' or attack class name
    attack_sample_idx: int   # Sample index where attack begins (-1 if normal)


NOMINAL_VDD = 3.30          # Volts
NOMINAL_IDD_BASE = 18.0     # mA baseline
NOMINAL_CLK_MHZ = 48.0      # MHz
NOMINAL_CYCLES = 110        # Expected AES-128 hardware/fast-SW cycle count
CYCLE_TOLERANCE = 4         # +/- 4 cycles expected window
NOMINAL_REQ_RATE = 50.0     # Normal request rate (Hz)
FS_HZ = 2_000_000           # 2 MSPS ADC sampling rate
WINDOW_SAMPLES = 128        # Samples per monitored window


def _generate_normal_window(rng: np.random.Generator) -> TraceWindow:
    t = np.arange(WINDOW_SAMPLES)
    # 10 AES-128 rounds + key schedule ripple on IDD
    round_ripple = 2.2 * np.sin(2 * np.pi * t / 11.0) + 0.8 * np.cos(2 * np.pi * t / 5.5)
    idd = NOMINAL_IDD_BASE + round_ripple + rng.normal(0.0, 0.35, WINDOW_SAMPLES)
    vdd = NOMINAL_VDD - 0.002 * (idd - NOMINAL_IDD_BASE) + rng.normal(0.0, 0.008, WINDOW_SAMPLES)
    clk = NOMINAL_CLK_MHZ + rng.normal(0.0, 0.08, WINDOW_SAMPLES)
    cycles = int(NOMINAL_CYCLES + rng.integers(-2, 3))
    req_rate = float(max(1.0, NOMINAL_REQ_RATE + rng.normal(0.0, 8.0)))
    return TraceWindow(
        vdd=vdd,
        idd=idd,
        clk_freq_mhz=clk,
        cycle_count=cycles,
        request_rate_hz=req_rate,
        label="normal",
        attack_sample_idx=-1,
    )


def _inject_voltage_glitch(rng: np.random.Generator) -> TraceWindow:
    w = _generate_normal_window(rng)
    idx = int(rng.integers(15, WINDOW_SAMPLES - 15))
    width = int(rng.integers(2, 6))
    # Crowbar under-voltage (-0.8V to -1.6V) or over-voltage (+0.7V to +1.2V)
    polarity = -1.0 if rng.random() < 0.8 else 1.0
    mag = rng.uniform(0.75, 1.5) * polarity
    w.vdd[idx:idx + width] += mag
    w.idd[idx:idx + width] += abs(mag) * 12.0  # Current spike during crowbar
    w.label = "voltage_glitch"
    w.attack_sample_idx = idx
    return w


def _inject_clock_glitch(rng: np.random.Generator) -> TraceWindow:
    w = _generate_normal_window(rng)
    idx = int(rng.integers(15, WINDOW_SAMPLES - 10))
    width = int(rng.integers(1, 4))
    # Abrupt clock frequency spike (e.g., 48 MHz -> 85-130 MHz)
    w.clk_freq_mhz[idx:idx + width] += rng.uniform(35.0, 80.0)
    w.cycle_count += int(rng.integers(1, 6))
    w.label = "clock_glitch"
    w.attack_sample_idx = idx
    return w


def _inject_trace_collection(rng: np.random.Generator) -> TraceWindow:
    w = _generate_normal_window(rng)
    # Abnormally high-rate repeated encryption requests (e.g. 500 - 2500 req/s)
    w.request_rate_hz = float(rng.uniform(450.0, 2500.0))
    # Slightly elevated average current due to continuous duty cycle
    w.idd += rng.uniform(1.5, 3.5)
    w.label = "trace_collection"
    w.attack_sample_idx = 0
    return w


def _inject_timing_anomaly(rng: np.random.Generator) -> TraceWindow:
    w = _generate_normal_window(rng)
    # Cycle count outside [NOMINAL_CYCLES - CYCLE_TOLERANCE, NOMINAL_CYCLES + CYCLE_TOLERANCE]
    if rng.random() < 0.5:
        w.cycle_count = int(NOMINAL_CYCLES - rng.integers(10, 35))  # Premature abort / skip
    else:
        w.cycle_count = int(NOMINAL_CYCLES + rng.integers(10, 40))  # Stall / bus contention
    w.label = "timing_anomaly"
    w.attack_sample_idx = 0
    return w


def _inject_power_tamper(rng: np.random.Generator) -> TraceWindow:
    w = _generate_normal_window(rng)
    # Inserted external shunt shifts DC VDD down by 0.12-0.30V and alters baseline IDD
    v_drop = rng.uniform(0.12, 0.30)
    w.vdd -= v_drop
    w.idd += rng.uniform(2.5, 6.0)
    w.label = "power_tamper"
    w.attack_sample_idx = 0
    return w


ATTACK_GENERATORS = {
    "voltage_glitch": _inject_voltage_glitch,
    "clock_glitch": _inject_clock_glitch,
    "trace_collection": _inject_trace_collection,
    "timing_anomaly": _inject_timing_anomaly,
    "power_tamper": _inject_power_tamper,
}


def generate_dataset(
    n_normal: int = 1000,
    n_per_attack: int = 200,
    seed: int = 42,
) -> List[TraceWindow]:
    """Generate a shuffled dataset of normal and attack TraceWindows (SIMULATED)."""
    rng = np.random.default_rng(seed)
    windows: List[TraceWindow] = []
    for _ in range(n_normal):
        windows.append(_generate_normal_window(rng))
    for _, gen_fn in ATTACK_GENERATORS.items():
        for _ in range(n_per_attack):
            windows.append(gen_fn(rng))
    rng.shuffle(windows)
    return windows


if __name__ == "__main__":
    train_ds = generate_dataset(n_normal=1000, n_per_attack=200, seed=42)
    test_ds = generate_dataset(n_normal=500, n_per_attack=100, seed=999)
    print(f"[SIMULATED] Generated train={len(train_ds)} windows, test={len(test_ds)} windows")
