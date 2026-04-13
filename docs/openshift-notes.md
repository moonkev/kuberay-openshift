# OpenShift Deployment Notes for Ray / KubeRay

This document covers the issues we encountered when deploying a custom Ray
image via KubeRay on OpenShift and the fixes that were applied.

---

## 1. `/home/ray` directory permissions

**Symptom:** `/bin/bash: line 1: ray: command not found` — the Ray head pod
crashes immediately on startup even though the `ray` binary exists in the image.

**Root cause:** The `rayproject/ray` base image creates `/home/ray` with mode
`750` owned by `ray:users` (UID 1000, GID 100). OpenShift's *restricted* SCC
runs containers with an arbitrary UID (e.g. `1000750000`) in group `0` (root).
Because the "other" permission bits on `/home/ray` are `---`, the arbitrary UID
cannot traverse the directory at all — making every file under
`/home/ray/anaconda3/bin/` (including `ray` and `python`) inaccessible.

**Fix — Dockerfile:**

```dockerfile
USER root
RUN chgrp -R 0 /home/ray && \
    chmod -R g=u /home/ray && \
    ln -sf /home/ray/anaconda3/bin/ray /usr/local/bin/ray && \
    ln -sf /home/ray/anaconda3/bin/python /usr/local/bin/python
USER 1000
```

- `chgrp -R 0` assigns group `root` (GID 0) to every file under `/home/ray`.
- `chmod -R g=u` gives the group the same permissions the owner has.
- The symlinks into `/usr/local/bin` provide an additional fallback in case
  `PATH` is not propagated correctly.

This is the standard OpenShift pattern for making a home directory accessible
under an arbitrary UID.

---

## 2. `/dev/shm` is only 64 MB by default

**Symptom:** Ray starts but takes an extremely long time (~40+ seconds).
Sub-processes such as `ray_client_server` time out waiting for the node to
register with GCS, then exit with code 1, which kills the entire head process.

**Root cause:** Kubernetes defaults the `/dev/shm` tmpfs mount to 64 MB. Ray's
Plasma object store maps shared memory into `/dev/shm`. When the available
shared memory is too small, Ray falls back to slower file-backed memory which
delays startup significantly.

**Fix — Pod spec (both head and workers):**

```yaml
spec:
  volumes:
    - name: dshm
      emptyDir:
        medium: Memory
        sizeLimit: "2Gi"
  containers:
    - name: ray-head
      volumeMounts:
        - name: dshm
          mountPath: /dev/shm
```

> **Note:** The `sizeLimit` on a `Memory`-backed `emptyDir` counts against the
> container's memory limit, so make sure the pod's memory limit is large enough
> to accommodate both the object store and Ray's own processes.

---

## 3. Head pod needs adequate CPU

**Symptom:** Ray head starts but crashes within ~50 seconds. The
`ray_client_server` sub-process logs
`RuntimeError: Timed out waiting for node info` and exits with code 1.

**Root cause:** The Ray head runs 8+ sub-processes (GCS server, raylet,
dashboard, dashboard agent, monitor, runtime-env agent, log monitor,
ray\_client\_server). With only 0.5–1 CPU available, all of these compete for
time during startup. A single gRPC call (`GetInternalConfig`) was observed
taking over 7 seconds, and total startup exceeded 40 seconds — past the
`ray_client_server`'s internal 30-second timeout.

**Fix — Resource requests/limits:**

```yaml
resources:
  requests:
    cpu: "1"
    memory: "2Gi"
  limits:
    cpu: "2"
    memory: "4Gi"
```

Give the head pod at least 1 full CPU request (2 limit) so the startup
sub-processes can run concurrently without starvation.

---

## 4. `PATH` environment variable

**Symptom:** `ray: command not found` even after fixing directory permissions.

**Root cause:** The container's `ENV PATH` from the Dockerfile may not
propagate through all runtime layers, especially if:
- The image was built in OCI format (which can drop certain metadata).
- KubeRay or OpenShift overrides environment variables.
- The shell is non-interactive and `/home/ray/.bashrc` returns early.

**Fix — Pod spec (all containers):**

Explicitly set `PATH` in the container `env` so it is always injected by the
kubelet regardless of image format or shell behaviour:

```yaml
env:
  - name: PATH
    value: "/home/ray/anaconda3/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
```

---

## 5. Podman image format (`--format docker`)

**Symptom:** `WARN[0091] SHELL is not supported for OCI image format` during
the build, and the resulting image may be missing `ENV` or `SHELL` metadata.

**Root cause:** Podman defaults to OCI image format, which does not support the
`SHELL` directive. While this warning is generally harmless, it can cause
subtle issues with environment variable propagation if upstream layers rely on
`SHELL`.

**Fix — Build command:**

```bash
podman build --format docker -t ray-test-app:latest .
```

---

## Quick-reference checklist

| Concern | Where to fix | Key change |
|---|---|---|
| `/home/ray` inaccessible to arbitrary UID | Dockerfile | `chgrp -R 0 /home/ray && chmod -R g=u /home/ray` |
| `/dev/shm` too small (64 MB) | Pod spec (volumes) | `emptyDir` with `medium: Memory` mounted at `/dev/shm` |
| Head pod CPU starvation on startup | Pod spec (resources) | Request ≥ 1 CPU, limit ≥ 2 CPU for the head |
| `PATH` not propagated | Pod spec (env) | Explicit `PATH` env var on every container |
| OCI format drops `SHELL` metadata | Build command | `podman build --format docker` |
