# Simple Pi — Monte Carlo Estimation on Ray

A minimal example that estimates **Pi** by distributing random point sampling across a Ray cluster. Uses a single Python script with no external dependencies.

## What it demonstrates

- Defining a `@ray.remote` task
- Launching parallel tasks across workers
- Collecting results with `ray.get()`
- Deploying via `RayCluster` (interactive) or `RayJob` (automated)

## Files

```
sample_app.py     # The application — Monte Carlo Pi estimation
ray-cluster.yaml  # Long-lived RayCluster (head + 2 workers)
ray-job.yaml      # RayJob that creates an ephemeral cluster and runs the script
```

## Quick start

### Option 1 — Interactive on a long-lived cluster

```bash
# Deploy the cluster
oc apply -f ray-cluster.yaml
oc get pods -l app.kubernetes.io/name=ray-test --watch

# Copy and run the script on the head pod
oc cp sample_app.py $(oc get pod -l ray.io/node-type=head -o name | head -1):/tmp/sample_app.py
oc exec -it $(oc get pod -l ray.io/node-type=head -o jsonpath='{.items[0].metadata.name}') \
  -- python /tmp/sample_app.py

# Clean up
oc delete -f ray-cluster.yaml
```

### Option 2 — Automated via RayJob

```bash
# Create a ConfigMap with the script
oc create configmap ray-test-sample-app --from-file=sample_app.py

# Submit the job (creates its own cluster)
oc apply -f ray-job.yaml

# Watch progress
oc get rayjob ray-test-pi-job --watch

# The cluster auto-deletes 60s after the job finishes.
```

### Monitoring

```bash
# RayJob status
oc get rayjob ray-test-pi-job -o jsonpath='{.status.jobDeploymentStatus}'

# Submitter pod logs (application stdout)
oc logs -f $(oc get pod -l batch.kubernetes.io/job-name -o jsonpath='{.items[0].metadata.name}')

# Ray dashboard
oc port-forward svc/ray-test-pi-job-<id>-head-svc 8265:8265
# then open http://localhost:8265
```

## Customisation

| Parameter | Where | Default |
|---|---|---|
| Total samples | `sample_app.py` → `estimate_pi(total_samples=…)` | 10,000,000 |
| Number of tasks | `sample_app.py` → `estimate_pi(num_tasks=…)` | 10 |
| Worker replicas | `ray-cluster.yaml` / `ray-job.yaml` | 2 (min 1, max 4) |
| Resource limits | YAML files → `resources` | 1 CPU / 2 Gi per pod |
