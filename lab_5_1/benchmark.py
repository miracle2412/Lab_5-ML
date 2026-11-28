
"""
Laboratory Work No. 5.1

Performance benchmark for the asynchronous
Customer Visit Prediction API.
"""

import os
import time
import json

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests


BASE_URL = os.getenv(
    "API_URL",
    "http://localhost:8000"
).rstrip("/")

RESULTS_DIR = (
    Path(__file__).resolve().parent / "results"
)

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

CONCURRENCY_LEVELS = [1, 5, 10, 20]

REQUESTS_PER_EXPERIMENT = 100

POLL_INTERVAL = 0.05

TASK_TIMEOUT = 30

SEED = 42


# ==========================================
# 1. Synthetic customer generation
# ==========================================

def generate_customers(n):

    rng = np.random.default_rng(SEED)

    customers = []

    for _ in range(n):

        customer = {
            "recency": int(rng.integers(1, 13)),
            "history": round(
                float(rng.uniform(50, 1500)),
                2
            ),
            "mens": int(rng.integers(0, 2)),
            "womens": int(rng.integers(0, 2)),
            "newbie": int(rng.integers(0, 2)),
            "zip_code": str(
                rng.choice([
                    "Urban",
                    "Suburban",
                    "Rural"
                ])
            ),
            "channel": str(
                rng.choice([
                    "Web",
                    "Phone",
                    "Multichannel"
                ])
            )
        }

        customers.append(customer)

    return customers


# ==========================================
# 2. Single request benchmark
# ==========================================

def benchmark_request(customer):

    start = time.perf_counter()

    try:

        with requests.Session() as session:

            response = session.post(
                f"{BASE_URL}/predict",
                json=customer,
                timeout=10
            )

            response.raise_for_status()

            submission_ms = (
                time.perf_counter() - start
            ) * 1000

            task_id = response.json()["task_id"]

            deadline = start + TASK_TIMEOUT

            while time.perf_counter() < deadline:

                response = session.get(
                    f"{BASE_URL}/result/{task_id}",
                    timeout=10
                )

                response.raise_for_status()

                data = response.json()

                if data["status"] == "completed":

                    elapsed_ms = (
                        time.perf_counter() - start
                    ) * 1000

                    return {
                        "success": True,
                        "submission_ms": submission_ms,
                        "total_ms": elapsed_ms,
                        "inference_ms": (
                            data["result"]
                            ["inference_time_ms"]
                        ),
                        "error": None
                    }

                if data["status"] == "failed":

                    raise RuntimeError(
                        data.get("error")
                        or "Prediction failed."
                    )

                time.sleep(POLL_INTERVAL)

            raise TimeoutError(
                "Task processing timeout."
            )

    except Exception as error:

        return {
            "success": False,
            "submission_ms": None,
            "total_ms": (
                time.perf_counter() - start
            ) * 1000,
            "inference_ms": None,
            "error": str(error)
        }


# ==========================================
# 3. Concurrent benchmark
# ==========================================

def run_experiment(concurrency, customers):

    start = time.perf_counter()

    with ThreadPoolExecutor(
        max_workers=concurrency
    ) as executor:

        results = list(
            executor.map(
                benchmark_request,
                customers
            )
        )

    elapsed = time.perf_counter() - start

    data = pd.DataFrame(results)

    data["concurrency"] = concurrency

    successful = data[data["success"]]

    summary = {
        "concurrent_clients": concurrency,
        "total_requests": len(data),
        "successful_requests": len(successful),
        "failed_requests": (
            len(data) - len(successful)
        ),
        "success_rate_pct": (
            len(successful) / len(data) * 100
        ),
        "duration_seconds": elapsed,
        "throughput_requests_per_sec": (
            len(successful) / elapsed
        ),
        "mean_submission_ms": None,
        "mean_latency_ms": None,
        "p50_latency_ms": None,
        "p95_latency_ms": None,
        "p99_latency_ms": None,
        "mean_inference_ms": None
    }

    if not successful.empty:

        summary.update({
            "mean_submission_ms": float(
                successful["submission_ms"].mean()
            ),
            "mean_latency_ms": float(
                successful["total_ms"].mean()
            ),
            "p50_latency_ms": float(
                successful["total_ms"].quantile(0.50)
            ),
            "p95_latency_ms": float(
                successful["total_ms"].quantile(0.95)
            ),
            "p99_latency_ms": float(
                successful["total_ms"].quantile(0.99)
            ),
            "mean_inference_ms": float(
                successful["inference_ms"].mean()
            )
        })

    return summary, data


# ==========================================
# 4. Main experiment
# ==========================================

def main():

    print("=" * 75)
    print("CUSTOMER PREDICTION API")
    print("PERFORMANCE BENCHMARK")
    print("=" * 75)

    health = requests.get(
        f"{BASE_URL}/health",
        timeout=10
    )

    health.raise_for_status()

    if not health.json()["model_loaded"]:
        raise RuntimeError("ML model is not loaded.")

    customers = generate_customers(
        REQUESTS_PER_EXPERIMENT
    )

    print("\nWARM-UP PHASE")

    for customer in customers[:5]:

        result = benchmark_request(customer)

        if not result["success"]:
            raise RuntimeError(result["error"])

    print("Warm-up completed.")

    summaries = []
    detailed_results = []

    for concurrency in CONCURRENCY_LEVELS:

        print("\n" + "-" * 75)

        print(
            f"Concurrent clients: {concurrency}"
        )

        summary, data = run_experiment(
            concurrency,
            customers
        )

        summaries.append(summary)
        detailed_results.append(data)

        for key, value in summary.items():

            if isinstance(value, float):
                value = f"{value:.4f}"

            print(f"{key:35s}: {value}")

    summary_df = pd.DataFrame(summaries)

    details_df = pd.concat(
        detailed_results,
        ignore_index=True
    )

    summary_df.to_csv(
        RESULTS_DIR / "benchmark_summary.csv",
        index=False
    )

    details_df.to_csv(
        RESULTS_DIR / "benchmark_requests.csv",
        index=False
    )

    with open(
        RESULTS_DIR / "benchmark_summary.json",
        "w"
    ) as file:

        json.dump(
            summaries,
            file,
            indent=4,
            allow_nan=False
        )

    print("\n" + "=" * 75)
    print("BENCHMARK SUMMARY")
    print("=" * 75)

    columns = [
        "concurrent_clients",
        "success_rate_pct",
        "throughput_requests_per_sec",
        "mean_latency_ms",
        "p95_latency_ms"
    ]

    print(
        summary_df[columns]
        .round(2)
        .to_string(index=False)
    )

    print("\nAll benchmark results saved.")

    print("=" * 75)


if __name__ == "__main__":
    main()
