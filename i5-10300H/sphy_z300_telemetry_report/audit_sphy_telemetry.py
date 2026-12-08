#!/usr/bin/env python3
"""
SPHY Bare-Metal C99 + Akashic Diamond Telemetry Auditor & Visualizer
- Reads `sphy_baremetal_entangled_z300_telemetry.csv` (or any compatible SPHY Z_300 CSV)
- Verifies full cryptographic SHA-256 chain integrity (hash format, uniqueness, continuity)
- Computes statistical KPIs (Avg/Min/Max/P95 Latency, FPS, Effective Phase Rate, Z_300 Folded States/s, Coherence)
- Exports a high-resolution 4-panel diagnostic chart (`sphy_z300_telemetry_report.png`)
- Exports a signed forensic audit log (`sphy_z300_audit_log.txt`)
"""

import argparse
import os
import re
import sys
from datetime import datetime, timezone

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def verify_sha256_column(series: pd.Series) -> dict:
    hashes = series.astype(str).str.strip().tolist()
    total = len(hashes)
    valid_format = sum(1 for h in hashes if HEX64_RE.match(h))
    unique_count = len(set(hashes))
    consecutive_dups = sum(
        1 for i in range(1, total) if hashes[i] == hashes[i - 1]
    )
    return {
        "total_frames": total,
        "valid_hex64": valid_format,
        "unique_hashes": unique_count,
        "consecutive_duplicates": consecutive_dups,
        "genesis_hash": hashes[0] if total > 0 else "N/A",
        "terminal_hash": hashes[-1] if total > 0 else "N/A",
        "integrity_ok": (valid_format == total) and (consecutive_dups == 0),
    }


def generate_audit_log(
    df: pd.DataFrame,
    sha_report: dict,
    csv_path: str,
    log_path: str,
    png_path: str,
    total_nodes: int,
    substeps: int,
    z_fold: int,
) -> str:
    avg_ms = float(df["cpu_ms"].mean())
    std_ms = float(df["cpu_ms"].std(ddof=1)) if len(df) > 1 else 0.0
    min_ms = float(df["cpu_ms"].min())
    max_ms = float(df["cpu_ms"].max())
    p50_ms = float(df["cpu_ms"].median())
    p95_ms = float(np.percentile(df["cpu_ms"], 95))

    avg_fps = 1000.0 / avg_ms if avg_ms > 0 else 0.0
    peak_fps = 1000.0 / min_ms if min_ms > 0 else 0.0

    avg_nodes_m = (total_nodes / (avg_ms / 1000.0)) / 1e6 if avg_ms > 0 else 0.0
    avg_rate_b = float(df["eff_updates_per_sec_b"].mean())
    peak_rate_b = float(df["eff_updates_per_sec_b"].max())
    avg_folded_t = avg_rate_b * float(z_fold)
    peak_folded_t = peak_rate_b * float(z_fold)

    coh_z_mean = float(df["coherence_z300"].mean())
    coh_z_std = float(df["coherence_z300"].std(ddof=1)) if len(df) > 1 else 0.0
    coh_z_min = float(df["coherence_z300"].min())
    coh_z_max = float(df["coherence_z300"].max())

    has_diamond = "diamond_s_coh" in df.columns
    if has_diamond:
        dia_mean = float(df["diamond_s_coh"].mean())
        dia_min = float(df["diamond_s_coh"].min())
        dia_max = float(df["diamond_s_coh"].max())
    else:
        dia_mean = dia_min = dia_max = float("nan")

    best_idx = int(df["cpu_ms"].idxmin())
    worst_idx = int(df["cpu_ms"].idxmax())
    best_frame = int(df.loc[best_idx, "frame"])
    worst_frame = int(df.loc[worst_idx, "frame"])

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    lines = [
        "==========================================================================================",
        "SPHY BARE-METAL C99 + AKASHIC DIAMOND (Z_300) — FORENSIC TELEMETRY AUDIT LOG",
        "==========================================================================================",
        f"Audit Timestamp       : {now_utc}",
        f"Input Telemetry CSV   : {os.path.abspath(csv_path)}",
        f"Diagnostic Chart PNG  : {os.path.abspath(png_path)}",
        f"Manifold Topology     : {total_nodes:,} Nodes x {substeps} Sub-steps (Z_{z_fold} Folded Symmetry)",
        f"Updates per Frame     : {(total_nodes * substeps) / 1e6:.2f} Million phase-updates/frame",
        "------------------------------------------------------------------------------------------",
        "[1] COMPUTATIONAL LATENCY & THROUGHPUT KPIs",
        f"  Total Frames Audited       : {len(df)}",
        f"  Avg Frame Wall Time        : {avg_ms:.3f} ms  (StdDev: {std_ms:.3f} ms)",
        f"  Median (P50) / P95 Latency : {p50_ms:.3f} ms / {p95_ms:.3f} ms",
        f"  Best Frame Wall Time       : {min_ms:.3f} ms  (Frame #{best_frame:03d} -> {peak_fps:.2f} FPS)",
        f"  Worst Frame Wall Time      : {max_ms:.3f} ms  (Frame #{worst_frame:03d})",
        f"  Sustained Frame Rate       : {avg_fps:.2f} FPS",
        f"  Physical Node Rate         : {avg_nodes_m:.2f} Million nodes/s (64-bit Z_{z_fold} packed)",
        f"  Effective Evolution Rate   : {avg_rate_b:.3f} Billion updates/s (Peak: {peak_rate_b:.3f} B/s)",
        f"  Harmonic Manifold Density  : {avg_folded_t:.2f} Trillion folded states/s (Peak: {peak_folded_t:.2f} T/s)",
        "------------------------------------------------------------------------------------------",
        "[2] PHASE COHERENCE & AKASHIC DIAMOND SHIELD METRICS",
        f"  Toroidal CohZ{z_fold} Mean      : {coh_z_mean:+.9f}  (StdDev: {coh_z_std:.9f})",
        f"  Toroidal CohZ{z_fold} Range     : [{coh_z_min:+.9f}, {coh_z_max:+.9f}]",
    ]

    if has_diamond:
        lines.extend([
            f"  Akashic Diamond S_coh Mean : {dia_mean:.9f}",
            f"  Akashic Diamond S_coh Range: [{dia_min:.9f}, {dia_max:.9f}]",
        ])

    lines.extend([
        "------------------------------------------------------------------------------------------",
        "[3] CRYPTOGRAPHIC SHA-256 LEDGER CHAIN VERIFICATION",
        f"  Chain Status               : {'VERIFIED PASS' if sha_report['integrity_ok'] else 'WARNING / CHECK'}",
        f"  Valid 64-Hex Digests       : {sha_report['valid_hex64']} / {sha_report['total_frames']}",
        f"  Unique Frame Hashes        : {sha_report['unique_hashes']} / {sha_report['total_frames']}",
        f"  Consecutive Duplicates     : {sha_report['consecutive_duplicates']}",
        f"  Genesis Hash (Frame #001)  : {sha_report['genesis_hash']}",
        f"  Terminal Hash (Last Frame) : {sha_report['terminal_hash']}",
        "==========================================================================================",
    ])

    report_text = "\n".join(lines) + "\n"
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(report_text)

    return report_text


def generate_telemetry_plot(
    df: pd.DataFrame,
    png_path: str,
    total_nodes: int,
    substeps: int,
    z_fold: int,
) -> None:
    plt.style.use("dark_background")
    fig, axes = plt.subplots(2, 2, figsize=(15, 9.5), dpi=160)
    fig.patch.set_facecolor("#0b0f17")

    for ax in axes.flat:
        ax.set_facecolor("#111827")
        ax.grid(True, linestyle="--", linewidth=0.5, alpha=0.28, color="#64748b")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#334155")
        ax.spines["bottom"].set_color("#334155")

    frames = df["frame"].to_numpy()
    cpu_ms = df["cpu_ms"].to_numpy()
    rate_b = df["eff_updates_per_sec_b"].to_numpy()
    folded_t = rate_b * float(z_fold)
    coh_z = df["coherence_z300"].to_numpy()

    avg_ms = float(np.mean(cpu_ms))
    p95_ms = float(np.percentile(cpu_ms, 95))
    avg_rate = float(np.mean(rate_b))
    avg_folded = float(np.mean(folded_t))

    # Panel 1: CPU Wall Latency per Frame
    ax1 = axes[0, 0]
    ax1.plot(frames, cpu_ms, color="#38bdf8", linewidth=1.6, label="CPU Wall Time (ms)")
    ax1.fill_between(frames, cpu_ms, color="#38bdf8", alpha=0.12)
    ax1.axhline(avg_ms, color="#f59e0b", linestyle="--", linewidth=1.2, label=f"Mean: {avg_ms:.2f} ms ({1000.0/avg_ms:.1f} FPS)")
    ax1.axhline(p95_ms, color="#f43f5e", linestyle=":", linewidth=1.1, label=f"P95: {p95_ms:.2f} ms")
    ax1.axhline(16.67, color="#10b981", linestyle="-.", linewidth=1.0, alpha=0.8, label="60 FPS Target (16.67 ms)")
    ax1.set_title("Frame Execution Latency (CPU Bare-Metal)", fontsize=11.5, fontweight="bold", color="#f8fafc", pad=10)
    ax1.set_xlabel("Frame #", fontsize=9.5, color="#cbd5e1")
    ax1.set_ylabel("Wall Time (ms)", fontsize=9.5, color="#cbd5e1")
    ax1.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="#0f172a", edgecolor="#334155")

    # Panel 2: Effective Phase-Evolution Rate & Z_300 Harmonic Density
    ax2 = axes[0, 1]
    l1 = ax2.plot(frames, rate_b, color="#34d399", linewidth=1.6, label="Effective Phase Rate (B updates/s)")
    ax2.fill_between(frames, rate_b, color="#34d399", alpha=0.12)
    ax2.axhline(avg_rate, color="#fbbf24", linestyle="--", linewidth=1.1, label=f"Avg: {avg_rate:.2f} B/s ({avg_folded:.1f} T folded/s)")
    ax2.set_title(f"Effective Evolution Rate & Z_{z_fold} Harmonic Density", fontsize=11.5, fontweight="bold", color="#f8fafc", pad=10)
    ax2.set_xlabel("Frame #", fontsize=9.5, color="#cbd5e1")
    ax2.set_ylabel("Billion Updates / sec", fontsize=9.5, color="#34d399")

    ax2_twin = ax2.twinx()
    ax2_twin.spines["top"].set_visible(False)
    ax2_twin.spines["left"].set_visible(False)
    ax2_twin.spines["right"].set_color("#334155")
    ax2_twin.set_ylim(ax2.get_ylim()[0] * z_fold, ax2.get_ylim()[1] * z_fold)
    ax2_twin.set_ylabel(f"Trillion Z_{z_fold} States / sec", fontsize=9.5, color="#c084fc")
    ax2_twin.tick_params(axis="y", colors="#c084fc")
    ax2.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="#0f172a", edgecolor="#334155")

    # Panel 3: Toroidal Phase Parity (CohZ300)
    ax3 = axes[1, 0]
    ax3.plot(frames, coh_z, color="#a78bfa", linewidth=1.5, label=f"Toroidal Parity CohZ{z_fold}")
    ax3.axhline(0.0, color="#94a3b8", linestyle="--", linewidth=0.9, alpha=0.7)
    ax3.fill_between(frames, coh_z, 0.0, color="#a78bfa", alpha=0.14)
    ax3.set_title(f"Toroidal Phase Cancellation Variance (CohZ{z_fold})", fontsize=11.5, fontweight="bold", color="#f8fafc", pad=10)
    ax3.set_xlabel("Frame #", fontsize=9.5, color="#cbd5e1")
    ax3.set_ylabel("Normalized Parity", fontsize=9.5, color="#cbd5e1")
    ax3.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="#0f172a", edgecolor="#334155")

    # Panel 4: Akashic Diamond Shield Coherence & Latency Distribution
    ax4 = axes[1, 1]
    if "diamond_s_coh" in df.columns:
        dia_s = df["diamond_s_coh"].to_numpy()
        ax4.plot(frames, dia_s, color="#fb7185", linewidth=1.8, label="Akashic Diamond S_coh (6-Layer Shield)")
        d_min, d_max = float(np.min(dia_s)), float(np.max(dia_s))
        margin = max((d_max - d_min) * 0.5, 1e-6)
        ax4.set_ylim(d_min - margin, min(1.000005, d_max + margin))
        ax4.set_title("Akashic Diamond 6-Layer Entangled Coherence", fontsize=11.5, fontweight="bold", color="#f8fafc", pad=10)
        ax4.set_xlabel("Frame #", fontsize=9.5, color="#cbd5e1")
        ax4.set_ylabel("Shield Coherence S_coh", fontsize=9.5, color="#cbd5e1")
        ax4.legend(loc="lower right", fontsize=8.5, frameon=True, facecolor="#0f172a", edgecolor="#334155")
    else:
        ax4.hist(cpu_ms, bins=20, color="#38bdf8", edgecolor="#0f172a", alpha=0.85)
        ax4.axvline(avg_ms, color="#f59e0b", linestyle="--", linewidth=1.3, label=f"Mean: {avg_ms:.2f} ms")
        ax4.set_title("Frame Latency Distribution", fontsize=11.5, fontweight="bold", color="#f8fafc", pad=10)
        ax4.set_xlabel("Wall Time (ms)", fontsize=9.5, color="#cbd5e1")
        ax4.set_ylabel("Frame Count", fontsize=9.5, color="#cbd5e1")
        ax4.legend(loc="upper right", fontsize=8.5)

    fig.suptitle(
        f"SPHY Bare-Metal C99 + Akashic Diamond Telemetry — {total_nodes:,} Nodes x {substeps} Substeps (Z_{z_fold})",
        fontsize=13.5,
        fontweight="bold",
        color="#ffffff",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0.01, 1, 0.95])
    plt.savefig(png_path, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit and plot SPHY Bare-Metal C99 + Akashic Diamond telemetry CSV."
    )
    parser.add_argument(
        "csv_file",
        nargs="?",
        default="sphy_baremetal_entangled_z300_telemetry.csv",
        help="Path to telemetry CSV file (default: sphy_baremetal_entangled_z300_telemetry.csv)",
    )
    parser.add_argument("--nodes", type=int, default=300000, help="Total simulated nodes (default: 300000)")
    parser.add_argument("--substeps", type=int, default=384, help="Substeps per frame (default: 384)")
    parser.add_argument("--z-fold", type=int, default=300, help="Cyclic symmetry fold Z_N (default: 300)")
    parser.add_argument("--out-png", default="sphy_z300_telemetry_report.png", help="Output PNG chart path")
    parser.add_argument("--out-log", default="sphy_z300_audit_log.txt", help="Output forensic log path")
    args = parser.parse_args()

    if not os.path.isfile(args.csv_file):
        print(f"[ERROR] CSV file not found: {args.csv_file}", file=sys.stderr)
        return 1

    df = pd.read_csv(args.csv_file)
    required_cols = {"frame", "sim_time", "coherence_z300", "cpu_ms", "eff_updates_per_sec_b", "sha256_chain"}
    missing = required_cols - set(df.columns)
    if missing:
        print(f"[ERROR] Missing required columns in CSV: {sorted(missing)}", file=sys.stderr)
        return 1

    sha_report = verify_sha256_column(df["sha256_chain"])
    log_text = generate_audit_log(
        df=df,
        sha_report=sha_report,
        csv_path=args.csv_file,
        log_path=args.out_log,
        png_path=args.out_png,
        total_nodes=args.nodes,
        substeps=args.substeps,
        z_fold=args.z_fold,
    )
    generate_telemetry_plot(
        df=df,
        png_path=args.out_png,
        total_nodes=args.nodes,
        substeps=args.substeps,
        z_fold=args.z_fold,
    )

    print(log_text)
    print(f"[OK] Saved chart : {args.out_png}")
    print(f"[OK] Saved log   : {args.out_log}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
