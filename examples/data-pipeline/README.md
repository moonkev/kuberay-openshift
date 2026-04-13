# Data Pipeline — Custom Image Example

A production-style example that runs a **multi-module distributed data pipeline** on Ray. Demonstrates the recommended approach for real projects: packaging your code and dependencies into a custom container image.

## What it demonstrates

- Multi-module Python application with `@ray.remote` tasks
- Third-party dependencies (numpy, pandas) pre-installed in a custom image
- Task chaining (output of one remote task feeds into another)
- Per-partition parallel processing with driver-side aggregation
- Building and deploying a custom Ray image on OpenShift

## Architecture

```
Driver (head pod)
  │
  ├── generate_partition.remote(0) ──→ analyse_partition.remote() ──┐
  ├── generate_partition.remote(1) ──→ analyse_partition.remote() ──┤
  ├── generate_partition.remote(2) ──→ analyse_partition.remote() ──┤
  │   …                                                            │
  └── generate_partition.remote(7) ──→ analyse_partition.remote() ──┤
                                                                    │
                                              aggregate_results() ◄─┘
```

## Files

```
app/
  __init__.py
  main.py              # Entrypoint — orchestrates the pipeline
  data_generator.py    # Ray task — generates synthetic sensor DataFrames
  analysis.py          # Ray task — per-partition stats & anomaly detection
requirements.txt       # Python dependencies
Dockerfile             # Extends rayproject/ray:2.54.0
.dockerignore
ray-job.yaml           # RayJob CR — uses the custom image
```

## Quick start

### 1. Build and push the image

```bash
export IMAGE_REGISTRY=quay.io/myorg   # ← change to your registry

podman build -t ${IMAGE_REGISTRY}/ray-test-app:latest .
podman push ${IMAGE_REGISTRY}/ray-test-app:latest
```

> **Tip — OpenShift internal registry:**
> ```bash
> export IMAGE_REGISTRY=image-registry.openshift-image-registry.svc:5000/$(oc project -q)
> oc new-build --binary --name=ray-test-app --strategy=docker
> oc start-build ray-test-app --from-dir=. --follow
> ```

### 2. Update the manifest

```bash
sed -i "s|IMAGE_REGISTRY|${IMAGE_REGISTRY}|g" ray-job.yaml
```

### 3. Submit the RayJob

```bash
oc apply -f ray-job.yaml
```

### 4. Monitor

```bash
# Watch status
oc get rayjob ray-test-pipeline-job --watch

# Stream application logs from the submitter pod
oc logs -f $(oc get pod -l batch.kubernetes.io/job-name -o jsonpath='{.items[0].metadata.name}')
```

### 5. Check the result

```bash
oc get rayjob ray-test-pipeline-job -o jsonpath='{.status.jobDeploymentStatus}'
```

The cluster auto-deletes 120 seconds after the job completes.

## Why a custom image?

| Concern | ConfigMap / runtimeEnv | Custom Image |
|---|---|---|
| Multiple source files | ❌ awkward | ✅ just `COPY` the tree |
| Many pip dependencies | ❌ installed at job start every time | ✅ pre-installed, cached in layers |
| Private / internal packages | ❌ hard to wire credentials | ✅ install at build time with build secrets |
| Startup speed | slow (downloads deps) | fast (everything pre-baked) |
| Reproducibility | env may drift | image is immutable & tagged |

## Customisation

| Parameter | Where | Default |
|---|---|---|
| Partitions | `app/main.py` → `NUM_PARTITIONS` | 8 |
| Rows per partition | `app/main.py` → `ROWS_PER_PARTITION` | 50,000 |
| Worker replicas | `ray-job.yaml` | 2 (min 1, max 4) |
| Resource limits | `ray-job.yaml` → `resources` | 1 CPU / 2 Gi per pod |
| Python deps | `requirements.txt` | numpy, pandas |
