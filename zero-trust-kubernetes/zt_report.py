#!/usr/bin/env python3
"""Compile Zero Trust assurance evidence into a markdown report."""
import datetime
import json
import pathlib
import re
import sys

EV = pathlib.Path.home() / "zt-lab" / "evidence"


def trivy_counts(path):
    data = json.loads(path.read_text())
    counts = {"CRITICAL": 0, "HIGH": 0}
    for result in data.get("Results") or ():
        for vuln in result.get("Vulnerabilities") or ():
            sev = vuln.get("Severity")
            if sev in counts:
                counts[sev] += 1
    return counts


def kube_bench_summary(path):
    text = path.read_text()
    summary = {"PASS": 0, "FAIL": 0, "WARN": 0, "INFO": 0}
    marker = "== Summary total =="
    idx = text.find(marker)
    block = text[idx + len(marker):] if idx != -1 else text
    for match in re.finditer(r"(\d+)\s+checks\s+(PASS|FAIL|WARN|INFO)", block):
        summary[match.group(2)] = int(match.group(1))
    return summary


def kubescape_score(path):
    s = json.loads(path.read_text()).get("summaryDetails", {})
    return round(float(s.get("complianceScore", s.get("score", 0.0))), 1)


def lynis_index(path):
    m = re.search(r"hardening_index=(\d+)", path.read_text())
    return int(m.group(1)) if m else None


def main():
    probes = json.loads((EV / "probes.json").read_text())
    images = {
        p.name[len("trivy-"):-len(".json")]: trivy_counts(p)
        for p in sorted(EV.glob("trivy-*.json"))
    }
    kb = kube_bench_summary(EV / "kube-bench.txt")
    ks = kubescape_score(EV / "kubescape-nsa.json")
    ly = lynis_index(EV / "lynis-index.txt")

    all_probes_pass = all(p["pass"] for p in probes)
    no_critical = all(c["CRITICAL"] == 0 for c in images.values())
    verdict = "ASSURED" if (all_probes_pass and no_critical) else "NOT ASSURED"

    lines = [
        "# ZT-Shop Zero Trust Assurance Report",
        f"Generated: {datetime.datetime.now().isoformat(timespec='seconds')}",
        "",
        f"## Verdict: {verdict}",
        "",
        f"## Live control probes ({sum(1 for p in probes if p['pass'])}/{len(probes)} passed)",
        "| ID | Control | Expected | Actual | Result |",
        "|---|---|---|---|---|",
    ]
    lines += [
        f"| {p['id']} | {p['control']} | {p['expected']} | {p['actual']} | {'PASS' if p['pass'] else 'FAIL'} |"
        for p in probes
    ]
    lines += [
        "",
        "## Posture scans",
        f"- CIS benchmark (kube-bench): PASS={kb['PASS']} FAIL={kb['FAIL']} WARN={kb['WARN']}",
        f"- NSA/CISA hardening (kubescape, zt-shop): {ks}%",
        f"- Host hardening index (Lynis): {ly}",
        "",
        "## Image vulnerabilities (HIGH/CRITICAL)",
    ]
    lines += [
        f"- {img}: CRITICAL={c['CRITICAL']} HIGH={c['HIGH']}"
        for img, c in images.items()
    ]

    report = "\n".join(lines) + "\n"
    (EV / "zt-assurance-report.md").write_text(report)
    print(report)
    return 0 if verdict == "ASSURED" else 1


if __name__ == "__main__":
    sys.exit(main())
