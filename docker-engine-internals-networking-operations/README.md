# Container Engine Internals, Hardened Images, Networking & Operations

Hands-on lab covering pinned Docker Engine configuration (`27.5.1`), `containerd` and `runc` process ownership, `overlay2` copy-on-write and whiteouts, Linux namespaces and `cgroup v2` resource limits, multi-stage non-root image builds, private OCI registry distribution by digest, user-defined bridge networking, persistent storage with runtime hardening, Compose deployment, and incident triage.

## Contents

- `app/` — Flask/Redis visit counter API, `.dockerignore`, naive vs. multi-stage hardened `Dockerfile`
- `layers/` — `overlay2` layer-sharing demo `Dockerfile`
- `bin/` — `nw-hit` helper script for testing API replicas over `northwind-net`
- `proxy/` — read-only `nginx` reverse proxy configuration
- `compose/` — declarative Docker Compose stack (`nwc`) with internal backend network isolation
- `troubleshoot/` — `break-things.sh` incident drill and `findings.md` root-cause notes
- `validate.sh` — 36-point automated verification script
