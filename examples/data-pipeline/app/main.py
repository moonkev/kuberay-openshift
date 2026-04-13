"""
app/main.py — Entrypoint for the Ray application.

Orchestrates a distributed data-processing pipeline:
  1. Generate synthetic datasets in parallel
  2. Run per-partition analysis (stats + transformations)
  3. Aggregate results on the driver
"""

import ray
import time
from app.data_generator import generate_partition
from app.analysis import analyse_partition, aggregate_results


NUM_PARTITIONS = 8
ROWS_PER_PARTITION = 50_000


def run_pipeline():
    print(f"Starting pipeline: {NUM_PARTITIONS} partitions × "
          f"{ROWS_PER_PARTITION:,} rows each")
    start = time.time()

    # Step 1 — generate data partitions in parallel
    gen_futures = [
        generate_partition.remote(partition_id=i, num_rows=ROWS_PER_PARTITION)
        for i in range(NUM_PARTITIONS)
    ]

    # Step 2 — analyse each partition (chained task, no driver round-trip)
    analysis_futures = [
        analyse_partition.remote(partition_ref)
        for partition_ref in gen_futures
    ]

    # Step 3 — collect and aggregate on the driver
    partition_results = ray.get(analysis_futures)
    summary = aggregate_results(partition_results)

    elapsed = time.time() - start
    print(f"\n{'='*60}")
    print(f"Pipeline finished in {elapsed:.2f}s")
    print(f"{'='*60}")
    for key, value in summary.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    ray.init()

    resources = ray.cluster_resources()
    print(f"Cluster resources: {resources}\n")

    run_pipeline()

    ray.shutdown()
