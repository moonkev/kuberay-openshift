# KubeRay Examples on OpenShift

A collection of examples demonstrating how to run distributed [Ray](https://www.ray.io/) workloads on OpenShift using the [KubeRay](https://ray-project.github.io/kuberay/) operator.

## Prerequisites

| Requirement | Notes |
|---|---|
| OpenShift cluster | 4.x with `oc` CLI configured |
| KubeRay operator | Installed in the cluster |
| `oc` / `kubectl` | Logged in with a project/namespace selected |

Some examples have additional requirements (e.g. a container registry); see each example's own README.

## Examples

| Example | Description | Complexity |
|---|---|---|
| [simple-pi](examples/simple-pi/) | Monte Carlo Pi estimation — single script, no extra dependencies. Demonstrates `RayCluster` and `RayJob` with a ConfigMap. | Beginner |
| [data-pipeline](examples/data-pipeline/) | Multi-module data pipeline with numpy/pandas — custom container image. Production-style deployment pattern. | Intermediate |

## Which approach should I use?

| Approach | Best for |
|---|---|
| **Interactive `RayCluster`** | Exploratory work, notebooks, `ray job submit` from your laptop |
| **`RayJob` + ConfigMap** | Single-file scripts with no extra dependencies |
| **`RayJob` + custom image** | Production workloads, multi-module code, many dependencies |

## Adding a new example

1. Create a new directory under `examples/`.
2. Include all manifests, application code, Dockerfile (if needed), and a `README.md`.
3. Each example should be fully self-contained — a user should be able to `cd` into the directory and follow the README without needing files from elsewhere.
4. Add an entry to the table above.
