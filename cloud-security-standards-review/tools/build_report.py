#!/usr/bin/env python3
"""Build the NimbusPay cloud security standards review summary from collected evidence."""
import csv
import datetime
import json
import pathlib
import sys

BASE = pathlib.Path(__file__).resolve().parent.parent
EV = BASE / "evidence"
REGISTER = BASE / "register" / "controls.csv"
SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN")
EXCEPTIONS = [
    "Docker userland-proxy left enabled (CIS Docker s2): published ports on 127.0.0.1 depend on it; compensating control: ports bound to loopback only.",
    "Daemon-wide no-new-privileges not set (CIS Docker s2): conflicts with privileged kind nodes; applied per container instead.",
    "kind node containers run privileged (CIS Docker s5): lab-only Kubernetes; not permitted in production.",
    "Remaining Lynis suggestions (e.g. SSH Port, MaxSessions) accepted for this environment; review in next cycle.",
]


def lynis_index(path):
    """Return the Lynis hardening index (int) from a lynis-report.dat file."""
    for line in path.read_text().splitlines():
        if line.startswith("hardening_index="):
            return int(line.strip().split("=", 1)[1])
    raise ValueError(f"hardening_index not found in {path}")


def docker_bench_score(path):
    return int(json.loads(path.read_text()).get("score", 0))


def trivy_severity_counts(path):
    """Return {severity: count} for all vulnerabilities in a Trivy JSON report."""
    counts = {s: 0 for s in SEVERITIES}
    data = json.loads(path.read_text())
    for result in data.get("Results") or ():
        for v in result.get("Vulnerabilities") or ():
            sev = v.get("Severity")
            if sev in counts:
                counts[sev] += 1
    return counts


def checkov_failed(path):
    """Return the number of failed checks in a Checkov JSON report."""
    data = json.loads(path.read_text())
    items = data if isinstance(data, list) else [data]
    return sum(int(item.get("summary", {}).get("failed", 0)) for item in items)


def kube_bench_fail(path):
    return int(json.loads(path.read_text()).get("Totals", {}).get("total_fail", 0))


def verdict(before, after, lower_is_better, target=None):
    if target is not None:
        ok = after <= target if lower_is_better else after >= target
        return "MEETS" if ok else "GAP"
    if after == before:
        return "UNCHANGED"
    better = after < before if lower_is_better else after > before
    return "IMPROVED" if better else "REGRESSED"


def load_register():
    with REGISTER.open(newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        if r["responsibility"] == "Provider":
            r["evidence_status"] = "attestation"
        else:
            r["evidence_status"] = "present" if (BASE / r["evidence_file"]).is_file() else "MISSING"
    return rows


def main():
    metrics = []
    b, a = lynis_index(EV / "lynis-before.dat"), lynis_index(EV / "lynis-after.dat")
    metrics.append(("Host hardening index (Lynis)", b, a, verdict(b, a, lower_is_better=False)))

    b, a = docker_bench_score(EV / "docker-bench-before.log.json"), docker_bench_score(EV / "docker-bench-after.log.json")
    metrics.append(("Docker CIS benchmark score", b, a, verdict(b, a, lower_is_better=False)))

    b = trivy_severity_counts(EV / "trivy-legacy.json")["CRITICAL"]
    a = trivy_severity_counts(EV / "trivy-hardened.json")["CRITICAL"]
    metrics.append(("Image CRITICAL vulns (legacy -> hardened)", b, a, verdict(b, a, lower_is_better=True, target=0)))

    b, a = checkov_failed(EV / "checkov-before.json"), checkov_failed(EV / "checkov-after.json")
    metrics.append(("IaC CIS AWS failed checks (Checkov)", b, a, verdict(b, a, lower_is_better=True, target=0)))

    b, a = kube_bench_fail(EV / "kube-bench-before.json"), kube_bench_fail(EV / "kube-bench-after.json")
    metrics.append(("Kubernetes CIS failed checks (kube-bench)", b, a, verdict(b, a, lower_is_better=True)))

    psa_ok = "violates PodSecurity" in (EV / "psa-rejection.txt").read_text()
    metrics.append(("Pod Security 'restricted' enforced", "-", "yes" if psa_ok else "no", "MEETS" if psa_ok else "GAP"))

    register = load_register()
    missing = [r["control_id"] for r in register if r["evidence_status"] == "MISSING"]
    by_resp = {}
    for r in register:
        by_resp[r["responsibility"]] = by_resp.get(r["responsibility"], 0) + 1

    print("NimbusPay Cloud Security Standards Review summary")
    print(f"{'Metric':<44}{'Before':>8}{'After':>8}  Result")
    for name, b, a, v in metrics:
        print(f"{name:<44}{str(b):>8}{str(a):>8}  {v}")
    print(f"Controls: {len(register)} (" + ", ".join(f"{k} {v}" for k, v in sorted(by_resp.items())) + ")")
    print(f"Evidence missing: {', '.join(missing) if missing else 'none'}")

    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# NimbusPay Cloud Security Standards Review Summary",
        "",
        f"Generated: {now}",
        "",
        "## Metrics",
        "",
        "| Metric | Before | After | Result |",
        "|---|---|---|---|",
    ]
    lines += [f"| {n} | {b} | {a} | {v} |" for n, b, a, v in metrics]
    lines += [
        "",
        "## Control register",
        "",
        "| Control | Domain | CIS | NIST 800-53 | ISO 27001:2022 | Responsibility | Evidence |",
        "|---|---|---|---|---|---|---|",
    ]
    lines += [
        f"| {r['control_id']} | {r['domain']} | {r['cis_ref']} | {r['nist_800_53']} | "
        f"{r['iso27001_2022']} | {r['responsibility']} | {r['evidence_file']} ({r['evidence_status']}) |"
        for r in register
    ]
    lines += ["", "## Accepted exceptions (residual risk)", ""] + [f"- {e}" for e in EXCEPTIONS]

    out = EV / "review-report.md"
    out.write_text("\n".join(lines) + "\n")
    print(f"Report written to {out.relative_to(BASE)}")
    bad = [m for m in metrics if m[3] in ("GAP", "REGRESSED")]
    sys.exit(1 if bad or missing else 0)


if __name__ == "__main__":
    main()
