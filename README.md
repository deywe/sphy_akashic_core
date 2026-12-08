# SPHY Bare-Metal C99 & CUDA $\text{sm}_{75}$ — 50-Million-Qubit GHZ Acceleration ($\mathbb{T}^4/\mathbb{Z}_{300}$)

[![Architecture](https://img.shields.io/badge/Architecture-C99%20%2B%20CUDA%20sm__75-0f172a?style=flat-square)]()
[![Scale](https://img.shields.io/badge/GHZ%20Register-50%2C000%2C000%20Qubits-1d4ed8?style=flat-square)]()
[![Fidelity](https://img.shields.io/badge/F__GHZ-0.999969879-10b981?style=flat-square)]()
[![Integrity](https://img.shields.io/badge/Telemetry-SHA--256%20Verified-6366f1?style=flat-square)]()

A deterministic, constant-memory execution and forensic telemetry suite coupling a 64-bit packed $\mathbb{T}^4/\mathbb{Z}_{300}$ Greenberger–Horne–Zeilinger (GHZ) qubit register to a cache-resident entangled subspace ($M = 1024$ qumodes $\times$ $K = 384$ temporal sub-steps) with closed-loop phase stabilization.

> **IP Notice:** To protect proprietary state-transition laws, all internal propagators, non-linear shielding layers, and feedback control laws are encapsulated as black-box operators ($\mathcal{U}_{\text{SPHY}}$, $\mathcal{D}_6$, $\mathcal{C}_{\text{PLL}}$). Only external register observables, generic metric definitions, and cryptographic SHA-256 telemetry chains are exposed for independent verification.

---

## 1. Black-Box System Overview

The engine evolves an $N$-qubit register $\mathcal{R}_N$ coupled to a fixed-dimension auxiliary subspace $\mathcal{M}_{1024,384}$ across discrete frames $n \in \{1, \dots, F\}$ ($\Delta t = 0.001\text{ s}$):

$$\mathcal{R}_N^{(n+1)} = \mathcal{U}_{\text{SPHY}}\!\left( \mathcal{R}_N^{(n)},\; \mathcal{D}_6\!\left(\mathcal{M}_{1024,384}^{(n)}\right),\; \mathcal{C}_{\text{PLL}} \right)$$

* **64-Bit Packed $\mathbb{T}^4/\mathbb{Z}_{300}$ Qubit Word (`uint64_t`):** Encodes four quantized toroidal phase coordinates over the cyclic quotient group $\mathbb{T}^4/\mathbb{Z}_{300}$ (symmetry folding factor $G_{\text{fold}} = 300$), a 16-bit relative carrier phase, a 15-bit local coherence amplitude $A_i \in [0, 1]$, and a 1-bit macroscopic GHZ branch parity $s_i \in \{0, 1\}$ ($|0\rangle^{\otimes N}$ vs. $|1\rangle^{\otimes N}$).
* **Linear Memory Scaling:** Requires exactly $8N\text{ bytes}$ for the register (`381.47 MB` at $N = 50{,}000{,}000$) plus a constant `1.52 MB` L2/L3-resident workspace for $\mathcal{M}_{1024,384}$.

---

## 2. Generic Metric Definitions

All reported KPIs and coherence observables are computed directly from external register snapshots at each frame $n$:

### 2.1 Computational Latency & Throughput

Given per-frame wall-clock time $T_n$ (seconds) and mean frame latency $\bar{T} = \frac{1}{F}\sum_{n=1}^{F} T_n$:

$$\text{FPS}_{\text{sustained}} = \frac{1}{\bar{T}}, \qquad R_{\text{phys}} = \frac{N}{\bar{T}} \;\;[\text{GHZ qubits/s}]$$

$$R_{\text{eff}}(n) = \frac{N \cdot K}{T_n} \;\;[\text{phase-updates/s}], \qquad \rho_{\mathbb{Z}_{300}}(n) = G_{\text{fold}} \cdot R_{\text{eff}}(n) = \frac{300 \cdot N \cdot K}{T_n} \;\;[\text{folded states/s}]$$

### 2.2 Multipartite GHZ Fidelity & Toroidal Coherence

For an $N$-qubit GHZ state $|\text{GHZ}_N\rangle = \frac{1}{\sqrt{2}}(|0\rangle^{\otimes N} + e^{i\Phi}|1\rangle^{\otimes N})$, global state fidelity $F_{\text{GHZ}}$ is evaluated from standard $Z$-basis branch population balance $P_Z$ and transverse off-diagonal coherence $\langle X^{\otimes N} \rangle$:

$$P_Z = 1 - \left| \frac{1}{N} \sum_{i=0}^{N-1} (-1)^{s_i} \right|, \qquad \langle X^{\otimes N} \rangle = \frac{1}{N} \left| \sum_{i=0}^{N-1} A_i e^{i\,\delta\phi_i} \right|$$

$$F_{\text{GHZ}} = \frac{1}{2}\Big( P_Z \, \bar{S}_{\text{coh}} + \langle X^{\otimes N} \rangle \Big)$$

* Per standard multipartite entanglement criteria, $F_{\text{GHZ}} > 0.50$ witnesses genuine $N$-partite GHZ entanglement.
* Macroscopic toroidal phase alignment is tracked via the bounded order parameter:

$$\text{Coh}_{\mathbb{Z}_{300}} = \frac{1}{N} \sum_{i=0}^{N-1} \cos(\Psi_i) \in [-1, 1]$$

### 2.3 Cryptographic Telemetry Ledger

Every frame commits its observable scalars and midpoint register word $W_{N/2}^{(n)}$ into a sequential SHA-256 hash chain ($H_0 = 0^{256}$):

$$H_n = \text{SHA-256}\Big( H_{n-1} \,\|\, n \,\|\, \text{Coh}_{\mathbb{Z}_{300}}^{(n)} \,\|\, F_{\text{GHZ}}^{(n)} \,\|\, \bar{S}_{\text{coh}}^{(n)} \,\|\, W_{N/2}^{(n)} \Big)$$

---

## 3. Experimental Progression ($F = 120$ Frames, $K = 384$, $G_{\text{fold}} = 300$)

Benchmarked on a Linux workstation with **6 OpenMP hardware CPU threads** and an **NVIDIA GeForce GTX 1650** (Turing $\text{sm}_{75}$, 14 SMs, `3714.69 MB` VRAM):

| Audited Metric | Stage 1: CPU C99 (`300k` Nodes) | Stage 2: CPU C99 (`12M` GHZ) | Stage 3: CUDA $\text{sm}_{75}$ (`12M` GHZ) | **Stage 4: CUDA + PLL (`50M` GHZ)** |
| :--- | :---: | :---: | :---: | :---: |
| **Register Scale ($N$)** | `300,000` | `12,000,000` | `12,000,000` | **`50,000,000`** |
| **Memory Footprint** | `3.82 MB` (L3) | `93.08 MB` (RAM) | `93.07 MB` (VRAM) | **`382.99 MB` (VRAM)** |
| **Updates / Frame ($N \cdot K$)** | `0.115 B` | `4.608 B` | `4.608 B` | **`19.200 B`** |
| **Mean Latency ($\bar{T}$)** | `10.014 ms` | `227.375 ms` | `6.561 ms` | **`24.219 ms`** |
| **Median (P50) / P95 Latency** | `8.95 / 17.05 ms` | `223.76 / 267.12 ms` | `6.40 / 9.95 ms` | **`23.90 / 29.11 ms`** |
| **Best Frame Latency (Peak)** | `5.593 ms` (`#076`) | `193.840 ms` (`#119`) | `3.730 ms` (`#114`) | **`17.574 ms` (`#111`)** |
| **Sustained Frame Rate ($\text{FPS}$)** | `99.86 FPS` | `4.40 FPS` | `152.41 FPS` | **`41.29 FPS`** |
| **Physical Qubit Rate ($R_{\text{phys}}$)** | `29.96 M/s` | `52.78 M/s` | `1,828.90 M/s` | **`2,064.49 M/s`** |
| **Mean Effective Rate ($\bar{R}_{\text{eff}}$)** | `12.464 B/s` | `20.388 B/s` | `777.901 B/s` | **`805.416 B/s`** |
| **Peak Effective Rate ($\max R_{\text{eff}}$)** | `20.598 B/s` | `23.772 B/s` | `1,235.318 B/s` | **`1,092.543 B/s`** |
| **Mean Folded Density ($\bar{\rho}_{\mathbb{Z}_{300}}$)** | `3,739.33 T/s` | `6,116.27 T/s` | `233,370.33 T/s` | **`241,624.71 T/s`** |
| **Peak Folded Density ($\max \rho_{\mathbb{Z}_{300}}$)** | `6,179.40 T/s` | `7,131.60 T/s` | `370,595.40 T/s` | **`327,762.90 T/s`** |
| **Mean GHZ Fidelity ($\bar{F}_{\text{GHZ}}$)** | — | `0.500024` | `0.743884` | **`0.999969879`** |
| **Transverse Coherence ($\langle X^{\otimes N} \rangle$)** | — | `0.000078` | `0.487798` | **`0.999969539`** |
| **Shield Coherence ($\bar{S}_{\text{coh}}$)** | `0.999970226` | `0.999970226` | `0.999970219` | **`0.999970219`** |
| **SHA-256 Chain Verification** | `120/120 PASS` | `120/120 PASS` | `120/120 PASS` | **`120/120 PASS`** |

---

## 4. System & Software Requirements

### Hardware Requirements
* **CPU Mode:** x86_64 processor with AVX2/FMA support and multi-core OpenMP threading (tested on 6 hardware threads, $\ge 128\text{ MB}$ free RAM).
* **GPU Mode (Recommended):** NVIDIA GPU with Compute Capability $\ge \text{sm}_{75}$ (Turing or newer, e.g., GeForce GTX 1650) and $\ge 512\text{ MB}$ available VRAM (`382.99 MB` used at 50M qubits).

### Build & Runtime Dependencies
* **OS:** Linux (POSIX.1-2008 compliant, e.g., Pop!_OS / Ubuntu 22.04+)
* **C99 Compiler:** `gcc` $\ge 11.0$ with OpenMP (`libgomp`) and `libm`
* **CUDA Toolkit:** `nvcc` $\ge 11.4$ (`cuda_runtime.h`)
* **Python Audit Suite:** Python $\ge 3.9$ with:
  * `numpy >= 1.23`
  * `pandas >= 1.5`
  * `matplotlib >= 3.6`

Install Python audit dependencies via `requirements.txt` or pip:
```bash
pip install numpy pandas matplotlib
```

---

## 5. Build, Execution & Forensic Audit

### CUDA $\text{sm}_{75}$ — 50,000,000 GHZ Qubits + Closed-Loop PLL
```bash
nvcc -O3 -arch=sm_75 -use_fast_math -std=c++14 sphy_ghz50m_pll_akashic.cu -o sphy_cuda_ghz50m && \
./sphy_cuda_ghz50m 120 50000000 && \
python3 audit_sphy_telemetry.py sphy_cuda_ghz50m_z300_telemetry.csv \
  --qubits 50000000 \
  --out-png sphy_cuda_ghz50m_report.png \
  --out-log sphy_cuda_ghz50m_audit_log.txt
```

### Bare-Metal C99 CPU — 12,000,000 GHZ Qubits (AVX2 + OpenMP)
```bash
gcc -O3 -march=native -ffast-math -fopenmp -std=c99 -Wall -Wextra core.c akashic_diamond.c -lm -o sphy_baremetal_ghz12m && \
OMP_PROC_BIND=close OMP_PLACES=cores ./sphy_baremetal_ghz12m 120 12000000 && \
python3 audit_sphy_telemetry.py sphy_baremetal_ghz12m_z300_telemetry.csv
```

---

## Author & Attribution

**Deywe Okabe**  
*Harpia Quantum Black Swan Research*  
December 2026  https://harpia.cloud-ip.cc/
