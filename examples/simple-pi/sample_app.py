"""
Sample Ray application — distributed Monte Carlo estimation of Pi.

This script demonstrates:
  - Defining a Ray remote task
  - Running tasks in parallel across the cluster
  - Collecting and aggregating results
"""

import ray
import random
import time

# -- Remote task -----------------------------------------------------------

@ray.remote
def sample_points(num_samples: int) -> int:
    """Return the count of random points that fall inside the unit circle."""
    inside = 0
    for _ in range(num_samples):
        x, y = random.random(), random.random()
        if x * x + y * y <= 1.0:
            inside += 1
    return inside


# -- Main ------------------------------------------------------------------

def estimate_pi(total_samples: int = 10_000_000, num_tasks: int = 10) -> float:
    """Distribute the sampling across *num_tasks* Ray tasks."""
    samples_per_task = total_samples // num_tasks

    print(f"Launching {num_tasks} tasks, each sampling {samples_per_task:,} points …")
    start = time.time()

    futures = [sample_points.remote(samples_per_task) for _ in range(num_tasks)]
    results = ray.get(futures)

    total_inside = sum(results)
    pi_estimate = 4.0 * total_inside / total_samples
    elapsed = time.time() - start

    print(f"Estimated Pi  = {pi_estimate:.6f}")
    print(f"Total samples = {total_samples:,}")
    print(f"Elapsed time  = {elapsed:.2f}s")
    return pi_estimate


if __name__ == "__main__":
    # When submitted via RayJob the runtime env is already initialised.
    # ray.init() with no args connects to the running cluster.
    ray.init()

    cluster_resources = ray.cluster_resources()
    print("Cluster resources:", cluster_resources)

    estimate_pi()

    ray.shutdown()
