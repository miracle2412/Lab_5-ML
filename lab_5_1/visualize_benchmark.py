
"""
Performance visualization for Laboratory Work No. 5.1.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent

RESULTS_DIR = BASE_DIR / "results"

FIGURES_DIR = BASE_DIR / "figures"

FIGURES_DIR.mkdir(
    parents=True,
    exist_ok=True
)

data = pd.read_csv(
    RESULTS_DIR / "benchmark_summary.csv"
)

plt.style.use("seaborn-v0_8-whitegrid")

plt.rcParams.update({
    "font.size": 11,
    "axes.titlesize": 14,
    "axes.spines.top": False,
    "axes.spines.right": False
})

PRIMARY = "#6366F1"
POSITIVE = "#10B981"
SECONDARY = "#94A3B8"
ACCENT = "#F59E0B"

x = data["concurrent_clients"].astype(str)

fig, axes = plt.subplots(
    2, 2,
    figsize=(15, 10)
)

fig.suptitle(
    "Customer Prediction API — Performance Benchmark",
    fontsize=20,
    fontweight="bold"
)

# 1. Throughput

ax = axes[0, 0]

bars = ax.bar(
    x,
    data["throughput_requests_per_sec"],
    color=PRIMARY
)

ax.bar_label(
    bars,
    fmt="%.1f",
    padding=5
)

ax.set_title("Request Throughput")
ax.set_xlabel("Concurrent Clients")
ax.set_ylabel("Completed Tasks per Second")
ax.margins(y=0.2)


# 2. End-to-end latency

ax = axes[0, 1]

for column, label, color in [
    ("mean_latency_ms", "Mean", PRIMARY),
    ("p95_latency_ms", "P95", ACCENT),
    ("p99_latency_ms", "P99", SECONDARY)
]:

    ax.plot(
        x,
        data[column],
        marker="o",
        linewidth=2.5,
        label=label,
        color=color
    )

ax.set_title("End-to-End Latency")
ax.set_xlabel("Concurrent Clients")
ax.set_ylabel("Latency (ms)")
ax.legend()


# 3. Submission and inference time

ax = axes[1, 0]

ax.plot(
    x,
    data["mean_submission_ms"],
    marker="o",
    color=PRIMARY,
    linewidth=2.5,
    label="Task submission"
)

ax.plot(
    x,
    data["mean_inference_ms"],
    marker="o",
    color=POSITIVE,
    linewidth=2.5,
    label="ML inference"
)

ax.set_title("Request Processing Time")
ax.set_xlabel("Concurrent Clients")
ax.set_ylabel("Time (ms)")
ax.legend()


# 4. Success rate

ax = axes[1, 1]

bars = ax.bar(
    x,
    data["success_rate_pct"],
    color=[
        POSITIVE if value == 100
        else ACCENT
        for value in data["success_rate_pct"]
    ]
)

ax.bar_label(
    bars,
    fmt="%.1f%%",
    padding=5
)

ax.set_title("Request Success Rate")
ax.set_xlabel("Concurrent Clients")
ax.set_ylabel("Success Rate (%)")
ax.set_ylim(0, 115)

plt.tight_layout(
    rect=[0, 0, 1, 0.95]
)

output_path = (
    FIGURES_DIR
    / "performance_dashboard.png"
)

plt.savefig(
    output_path,
    dpi=250,
    bbox_inches="tight",
    facecolor="white"
)

plt.close()

print("=" * 60)
print("PERFORMANCE DASHBOARD GENERATED")
print("=" * 60)

print(f"Saved to: {output_path}")
