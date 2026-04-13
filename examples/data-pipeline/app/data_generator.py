"""
app/data_generator.py — Ray remote tasks that produce synthetic data.
"""

import ray
import numpy as np
import pandas as pd


@ray.remote
def generate_partition(partition_id: int, num_rows: int) -> pd.DataFrame:
    """Create a synthetic DataFrame that looks like sensor readings."""
    rng = np.random.default_rng(seed=partition_id)

    df = pd.DataFrame({
        "partition_id": partition_id,
        "timestamp": pd.date_range(
            start="2026-01-01", periods=num_rows, freq="s"
        ),
        "sensor_a": rng.normal(loc=50.0, scale=10.0, size=num_rows),
        "sensor_b": rng.normal(loc=100.0, scale=25.0, size=num_rows),
        "sensor_c": rng.uniform(low=0.0, high=1.0, size=num_rows),
        "category": rng.choice(["alpha", "beta", "gamma", "delta"],
                               size=num_rows),
    })

    print(f"[partition {partition_id}] generated {len(df):,} rows")
    return df
