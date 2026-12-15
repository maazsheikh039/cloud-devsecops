# Cloud Security Standards Review & Multi-Layer Hardening

Implements a multi-framework security standards review (`CIS Benchmarks`, `NIST SP 800-53 Rev. 5`, `ISO/IEC 27001:2022 Annex A`, and `CSA CCM v4`) with shared-responsibility validation and before/after remediation evidence across host OS hardening, Docker daemon and container hardening, Trivy vulnerability/secret/SBOM scanning, CIS AWS Terraform IaC checks, Kubernetes `kube-bench` and `restricted` Pod Security Admission, and automated report generation.

## Objectives

- Map security controls across `CIS Benchmarks`, `NIST SP 800-53 Rev. 5`, `ISO/IEC 27001:2022 Annex A`, and `CSA CCM v4` with `Customer`, `Shared`, and `Provider` ownership validated by `tools/validate_register.py`.
- Harden host SSH (`sshd` drop-in) and kernel network/pointer settings (`sysctl`), measuring improvements with before/after `Lynis` scans.
- Remediate Docker daemon settings (`icc: false`, `live-restore: true`, log rotation) and replace a privileged container with a hardened `payments-api` container, verified via `docker-bench-security`.
- Build a hardened `nimbus/payments-web:1.0` image (`python:3.12-slim`, non-root UID `10001`, `COPY`, `HEALTHCHECK`, no embedded secrets), gate fixable `CRITICAL` CVEs with Trivy, and generate a CycloneDX SBOM.
- Remediate baseline AWS Terraform (`iac/remediated/main.tf`) against CIS AWS Foundations checks using Checkov (corroborated by Trivy), harden `kube-bench` profiling checks and enforce `restricted` Pod Security Admission on Kubernetes `v1.30`, and compile `evidence/review-report.md` via `tools/build_report.py`.

## Tools Used

- **OS, Containers & Kubernetes:** Ubuntu/Lynis, `sshd`, `sysctl`, Docker Engine, `docker-bench-security`, `kind` (`v0.23.0`), `kubectl` (`v1.30.2`), `kube-bench` (`v0.8.0`), Kubernetes Pod Security Admission
- **Scanners, IaC & Automation:** Trivy (`v0.69.3`), Checkov (`3.2.x`), `jq`, Bash, Python 3

## Key Skills Demonstrated

- **Standards Crosswalk & Shared Responsibility:** Linking low-level configuration checks and before/after scan artifacts to multi-framework controls and explicit ownership boundaries.
- **Layered Infrastructure Hardening:** Applying remediations across SSH/kernel, Docker daemon/containers, container images/SBOMs, AWS Terraform IaC, and Kubernetes control plane/pod security.
- **Audit Reporting & Exception Governance:** Automating before/after metrics, register evidence checks, and documented risk exceptions (`build_report.py` and `check-lab.sh`).

## Troubleshooting Log

- **SSH configuration validation:** Tested `sshd -t` before reloading `ssh` and verified a second session before proceeding after hardening `sshd` and `sysctl`.
- **Kubernetes Pod Security Admission on Deployments:** Diagnosed why a non-compliant `Deployment` had `0/1` ready pods by inspecting `FailedCreate` events on the generated `ReplicaSet` pods, then added compliant pod/container `securityContext` settings and `/tmp` `emptyDir` volume.
- **Lab script & manifest normalization:** Fixed extracted lab typos including Python `__file__` and `NotImplementedError` stubs in `build_report.py`, `jq` filter syntax, missing `--` flags, and shell loop/variable formatting in `check-lab.sh`.
