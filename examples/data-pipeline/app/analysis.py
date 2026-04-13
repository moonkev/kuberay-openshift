"""
app/analysis.py — Per-partition analysis and cross-partition aggregation.
"""

from typing import Dict, Any, List
import ray
import numpy as np
import pandas as pd


@ray.remote
def analyse_partition(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Run analytics on a single partition and return a summary dict.

    Demonstrates using numpy / pandas inside a Ray task.
    """
    partition_id = int(df["partition_id"].iloc[0])

    # Descriptive statistics
    stats = df[["sensor_a", "sensor_b", "sensor_c"]].describe()

    # Derived feature — z-score anomaly flag
    z_a = np.abs((df["sensor_a"] - df["sensor_a"].mean()) / df["sensor_a"].std())
    anomaly_count = int((z_a > 3).sum())

    # Group-level aggregation
    category_means = (
        df.groupby("category")[["sensor_a", "sensor_b"]]
        .mean()
        .to_dict(orient="index")
    )

    result = {
        "partition_id": partition_id,
        "row_count": len(df),
        "sensor_a_mean": round(float(stats.loc["mean", "sensor_a"]), 4),
        "sensor_b_mean": round(float(stats.loc["mean", "sensor_b"]), 4),
        "sensor_c_mean": round(float(stats.loc["mean", "sensor_c"]), 4),
        "anomaly_count": anomaly_count,
        "category_means": category_means,
    }

    print(f"[partition {partition_id}] analysed — "
          f"anomalies={anomaly_count}, rows={len(df):,}")
    return result


def aggregate_results(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Combine per-partition summaries into a single report (runs on driver)."""
    total_rows = sum(r["row_count"] for r in results)
    total_anomalies = sum(r["anomaly_count"] for r in results)
    avg_sensor_a = np.mean([r["sensor_a_mean"] for r in results])
    avg_sensor_b = np.mean([r["sensor_b_mean"] for r in results])
    avg_sensor_c = np.mean([r["sensor_c_mean"] for r in results])

    return {
        "total_rows": f"{total_rows:,}",
        "total_anomalies": total_anomalies,
        "avg_sensor_a": round(float(avg_sensor_a), 4),
        "avg_sensor_b": round(float(avg_sensor_b), 4),
        "avg_sensor_c": round(float(avg_sensor_c), 4),
        "partitions_processed": len(results),
    }
