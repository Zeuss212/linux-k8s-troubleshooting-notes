# Linux, Docker and Kubernetes Troubleshooting Notes

Three small, synthetic labs show how to move from a symptom to a discriminating observation, a minimal fix, and a repeatable verification. They are designed as a public engineering notebook for common operational failures. No production cluster, account, or workload data is used.

```mermaid
flowchart LR
    A[Symptom] --> B[Collect observation]
    B --> C{Compare expected and actual}
    C --> D[Identify specific mismatch]
    D --> E[Apply one fix]
    E --> F[Repeat the same check]
```

## Quick Start

Python 3.12 or later is sufficient for the offline path. From the repository root:

```sh
python3 -m labcheck.demo
python3 -m unittest discover -s tests -v
```

The one-command demo checks before and after observations for all three labs. The real lab scripts use disposable resources:

```sh
sh scripts/linux-permissions.sh
sh scripts/docker-ports.sh
sh scripts/k8s-readiness.sh
```

The Docker lab needs Docker, curl, and the public image `python:3.12-alpine`. The Kubernetes lab uses a Docker version with `docker image save --platform`, kubectl 1.36, kind v0.33.0, `nginx:1.27-alpine`, and the kind node image pinned in the script. The Kubernetes script creates a uniquely named local cluster and temporary kubeconfig, then removes both on exit. It never uses your current kubectl context. The Linux permissions lab requires a non-root POSIX user.

## Observed results

On a local Docker host, a non-root Linux user received a read error at mode 000 and read the same file at mode 600. The Docker lab reached the HTTP server inside the first container, then reached it from the host after correcting the published target port. The kind lab moved from zero to one ready replica after changing the HTTP probe path. The offline CI job runs the Python examples and their unit tests.

## Labs

| Lab | Discriminating observation | Guide |
| --- | --- | --- |
| Linux file permissions | Effective user lacks the applicable read bit | [Permissions](docs/linux-permissions.md) |
| Docker port publishing | Container target port differs from listening port | [Ports](docs/docker-ports.md) |
| Kubernetes readiness | App responds at `/`, probe requests `/healthz` | [Readiness](docs/k8s-readiness.md) |

## Design notes

The Python checks accept observations and return stable diagnostic codes. They do not infer causes from a single generic error message. Tests include nearby divergent causes, such as a wrong client port and an unavailable application, to ensure each diagnosis remains specific. The scripts then exercise the same before and after conditions on disposable resources. The offline probe check distinguishes an unobserved response, a missing path and a failing HTTP handler. The real lab checks Kubernetes pod and deployment readiness.

## Repository map

```text
labcheck/             Pure Python diagnostic checks and offline demo
scripts/              Disposable real-system lab runners
docs/                 Commands, diagnostic evidence, fixes and verification
tests/                Unit tests for expected and divergent observations
requirements.txt      Python dependency manifest
.github/workflows/     CI for offline demo and tests
```

Released under the MIT License.
