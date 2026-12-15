# Modular Server Maintenance CLI in Bash

Implements a production-style server maintenance tool (`maint.sh`) in Bash with strict error handling (`set -Eeuo pipefail`), safe `KEY=VALUE` configuration parsing and validation, log analysis/rotation/pruning, atomic checksummed `tar.gz` backups with retention, single-instance `flock` locking, host health checks, automated `bats-core` tests, and idempotent `cron` scheduling.

## Objectives

- Enforce strict error handling, `ERR`/`EXIT`/`INT`/`TERM` traps, and temporary directory cleanup across normal runs, failures, and signals.
- Parse configuration files safely (`read`, regex validation, `printf -v`, and `10#` base-10 checks) without executing shell code via `source` or `eval`.
- Summarize logs with `awk`, rotate oversized logs via copy-truncate and `gzip`, and prune expired archives safely using `find ... -print0` and process substitution.
- Build verified `tar.gz` backups with `sha256sum` checks and retention pruning, guarded by non-blocking `flock` locks.
- Check services (`systemctl`), HTTP endpoints (`curl`), filesystem usage (`df`), and error-level journal entries (`journalctl`), returning explicit exit codes (`0`, `1`, `2`, `3`, `4`, `5`, `10`).
- Lint scripts with `shellcheck`, test behavior with `bats-core`, and schedule execution idempotently via `cron` with `timeout` and minimal environment testing (`env -i`).

## Tools Used

- **Shell & Testing:** Bash 5.2, `shellcheck`, `bats-core` (`v1.10.0`), `flock`, `timeout`, `cron`
- **System & Text Utilities:** `awk`, `sed`, `grep`, `find`, `gzip`, `tar`, `sha256sum`, `truncate`, `stat`, `curl`, `systemctl`, `journalctl`, `python3`

## Key Skills Demonstrated

- **Defensive Bash Architecture:** Separating CLI parsing (`getopts`), traps, and dispatch in `bin/maint.sh` from modular libraries (`common.sh`, `config.sh`, `rotate.sh`, `backup.sh`, `lock.sh`, `health.sh`) and a single `run_cmd` dry-run gate.
- **Safe Config & Atomic State Management:** Rejecting unknown keys, invalid ranges, and command injection payloads with exit code `3`, while staging backups in temporary directories and verifying checksums before publishing.
- **Operational Verification & Scheduling:** Validating behavior with isolated `bats` sandboxes, catching octal parsing regressions (`08`), and testing cron commands under `env -i` and transient `systemd` units.

## Troubleshooting Log

- **Strict mode traps & subshells:** Avoided `(( n++ ))` from `0` under `set -e` and avoided reading `HEALTH_FAILURES` through `if do_health || ...` or pipelines where `set -e` behavior or loop variables change.
- **Bats background file descriptors & negation:** Closed inherited fd 3 (`3>&-`) on backgrounded lock processes in `maint.bats` so Bats does not hang waiting for open descriptors, and used bracket/count assertions instead of `!` under `set -e`.
- **Cron environment & lab command normalization:** Tested cron commands with `env -i` and explicit `PATH`/absolute paths, and fixed extracted lab snippet typos (flag spacing, `crontab -l`, `cut -d' ' -f6-`, and regex/quoting syntax).
