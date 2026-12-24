# Threat Model: Real-Time Side-Channel Attack Detection Circuit

## 1. System Overview
This document defines the security boundaries, in-scope threats, and explicit out-of-scope (undetectable) threats for the Real-Time Side-Channel Attack Detection Circuit monitoring a target device executing AES-128.

## 2. Protected Assets
- **AES-128 Cryptographic Key**: The secret key stored on the target device.
- **Cryptographic Execution Integrity**: Correctness and expected timing of AES-128 operations.
- **Power & Clock Rails**: Integrity of the target device's supply voltage ($V_{DD}$), supply current ($I_{DD}$), and system clock ($CLK$).

## 3. In-Scope Threats (Detectable)
The detection circuit is designed to monitor physical and operational anomalies at the board/chip interface:

1. **Voltage Glitching (Fault Injection)**
   - Sudden under-voltage (crowbar/brownout) or over-voltage transients on $V_{DD}$ aimed at inducing instruction skips or bit flips during AES-128 rounds.
   - Detected via high-speed ADC sampling of $V_{DD}$ and deterministic threshold/slope triggers.

2. **Clock Glitching (Fault Injection)**
   - Abrupt clock frequency spikes, pulse-width narrowing, or missing clock edges injected to violate setup/hold times.
   - Detected via the dedicated clock monitor and cycle-count verification.

3. **Trace-Collection Behaviour (DPA/CPA Preparation)**
   - Abnormally repeated encryption requests, fixed/chosen-plaintext bursts, or unusually high request rates typical of automated power/timing trace acquisition.
   - Detected via request-rate counters and statistical/TinyML anomaly detection.

4. **Timing Anomalies**
   - AES-128 operation cycle counts falling outside the expected deterministic execution window (e.g., premature termination from fault injection or stalls/jitter from cache/bus contention).
   - Detected via a hardware/firmware cycle counter gated around each crypto operation.

5. **Power-Path Tampering**
   - Physical insertion of an external shunt resistor, series inductor, or probe-induced impedance in the $V_{DD}$ or $GND$ path that shifts the DC supply voltage, alters baseline current draw, or changes transient impedance.
   - Detected via baseline $V_{DD}$/$I_{DD}$ shift monitoring and statistical drift detection.

## 4. Out-of-Scope Threats (CANNOT Be Detected)
**The following threats CANNOT be detected by this circuit, and no part of this project claims otherwise:**

- **Passive Electromagnetic (EM) Probing**: Non-contact near-field H-field or E-field probes placed above the target IC package or PCB traces do not draw measurable current from the power rail or alter timing, and therefore leave no electrical signature on the monitored $V_{DD}$, $I_{DD}$, or $CLK$ lines.
- **Other Non-Contact / Passive Side-Channel Measurements**:
  - Acoustic or optical/photonic side-channel emissions.
  - PassiveRF/backscatter emissions.
  - Passive power-line monitoring conducted *upstream* of the detection circuit's isolation/shunt point without altering downstream voltage or current.
- **Software-Only / Remote Attacks**: Network or API-level attacks that do not manifest as abnormal request rates, timing shifts, or power anomalies.
- **Invasive Decapsulation / Microprobing**: Direct silicon-level probing that does not disturb power rail impedance or clock/timing integrity.

## 5. Response & Mitigation Actions
Upon flagging an anomaly, the circuit supports configurable responses:
- **Alert Line**: Asserts a hardware interrupt/GPIO flag.
- **Event Log**: Records timestamp, feature vector, and trigger tier.
- **Configurable Countermeasures**: Rate-limiting crypto requests, halting the crypto engine, or zeroizing the AES-128 key.
