#!/usr/bin/env python3
"""Validate the NimbusPay control register (CSV)."""
import argparse
import csv
import pathlib
import re
import sys

HEADER = [
    "control_id",
    "domain",
    "requirement",
    "cis_ref",
    "nist_800_53",
    "iso27001_2022",
    "csa_ccm_domain",
    "responsibility",
    "tool",
    "evidence_file",
]

CCM_DOMAINS = {
    "A&A", "AIS", "BCR", "CCC", "CEK", "DCS", "DSP",
    "GRC", "HRS", "IAM", "IPY", "IVS", "LOG", "SEF",
    "STA", "TVM", "UEM",
}
RESPONSIBILITY = {"Customer", "Shared", "Provider"}
NIST_RE = re.compile(r"^[A-Z]{2}-\d{1,2}(\(\d{1,2}\))?$")
ISO_RE = re.compile(r"^A\.[5-8]\.\d{1,2}$")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("register")
    ap.add_argument(
        "--check-evidence",
        action="store_true",
        help="also require evidence files to exist for non-provider controls",
    )
    args = ap.parse_args()
    path = pathlib.Path(args.register).resolve()
    base = path.parent.parent
    errors = []

    with path.open(newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != HEADER:
            print(f"ERROR header mismatch: {reader.fieldnames}")
            sys.exit(1)
        rows = list(reader)

    seen = set()
    evidence_needed = 0
    evidence_found = 0

    for lineno, row in enumerate(rows, start=2):
        cid = row.get("control_id") or "?"
        where = f"line {lineno} ({cid})"
        if cid in seen:
            errors.append(f"{where}: duplicate control_id")
        seen.add(cid)

        todo = set()
        for key in HEADER:
            val = (row.get(key) or "").strip()
            if not val:
                errors.append(f"{where}: field '{key}' is empty")
                todo.add(key)
            elif "TODO" in val:
                errors.append(f"{where}: field '{key}' still contains TODO")
                todo.add(key)

        if "nist_800_53" not in todo:
            for ref in row["nist_800_53"].split(";"):
                if not NIST_RE.match(ref.strip()):
                    errors.append(f"{where}: invalid NIST 800-53 id '{ref}'")

        if "iso27001_2022" not in todo:
            for ref in row["iso27001_2022"].split(";"):
                if not ISO_RE.match(ref.strip()):
                    errors.append(f"{where}: invalid ISO 27001:2022 Annex A id '{ref}'")

        if "csa_ccm_domain" not in todo and row["csa_ccm_domain"] not in CCM_DOMAINS:
            errors.append(f"{where}: unknown CSA CCM v4 domain '{row['csa_ccm_domain']}'")

        if "responsibility" not in todo:
            resp = row["responsibility"]
            if resp not in RESPONSIBILITY:
                errors.append(f"{where}: responsibility must be one of {sorted(RESPONSIBILITY)}")
            elif resp == "Provider":
                if row["evidence_file"] != "N/A":
                    errors.append(f"{where}: Provider controls use evidence_file N/A (attestation)")
            elif args.check_evidence and "evidence_file" not in todo:
                evidence_needed += 1
                if (base / row["evidence_file"]).is_file():
                    evidence_found += 1
                else:
                    errors.append(f"{where}: evidence file missing: {row['evidence_file']}")

    for e in errors:
        print(f"ERROR {e}")
    if errors:
        print(f"{len(errors)} error(s) found")
        sys.exit(1)

    counts = {r: sum(1 for x in rows if x["responsibility"] == r) for r in ("Customer", "Shared", "Provider")}
    print(
        f"Register OK: {len(rows)} controls "
        f"(Customer={counts['Customer']}, Shared={counts['Shared']}, Provider={counts['Provider']})"
    )
    if args.check_evidence:
        print(f"Evidence check: {evidence_found}/{evidence_needed} files present")


if __name__ == "__main__":
    main()
