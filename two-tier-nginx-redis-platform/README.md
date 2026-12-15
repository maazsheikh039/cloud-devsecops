# Two-Tier Web & Cache Automation with Ansible

Automates provisioning, security baseline hardening, Nginx web tier deployment, encrypted Redis cache configuration, drift remediation, and rolling updates across Ubuntu 22.04 nodes using `ansible-core`, reusable roles, chained handlers, and Ansible Vault.

## Objectives

- Bootstrap bare Ubuntu 22.04 nodes that lack Python using idempotent `raw` execution before running Python-backed modules.
- Apply a consistent system baseline (packages, group membership, user accounts, `visudo`-validated sudoers rules, and MOTD templates).
- Deploy and validate an Nginx web tier using Jinja2 templates, virtual host symlinks, and chained validate-then-reload handlers.
- Deploy a password-protected Redis tier using Ansible Vault secrets, `no_log: true`, and restricted file permissions (`0640`).
- Orchestrate the full platform via `site.yml` using `import_playbook`, tags, `--limit`, `--check --diff`, and `serial: 1` rolling updates.

## Tools Used

- **Automation & Secrets:** `ansible-core` (2.15.x), `ansible-playbook`, `ansible-inventory`, `ansible-config`, `ansible-vault`, `ansible-galaxy`, Jinja2 templates
- **Target Services & OS:** Ubuntu 22.04, Nginx, Redis (`redis-server`, `redis-tools`), OpenSSH, `sudo` / `visudo`
- **Container & Host Tooling:** Docker, `docker.io`, `openssl`, `tree`, `curl`, Bash, Python 3 (`venv`)

## Key Skills Demonstrated

- **Idempotent Infrastructure as Code:** Combining `changed_when`, `apt` cache TTLs, declarative file/service states, and role defaults/group_vars/host_vars precedence.
- **Safe Configuration & Secret Management:** Using `validate: "visudo -cf %s"` and pre-reload `nginx -t` checks to prevent broken configs from going live, paired with AES256 Vault encryption and `no_log: true`.
- **Resilient Rollouts & Drift Control:** Detecting manual drift with `--check --diff`, targeting subsets with `--tags` and `--limit`, and containing bad changes using `serial: 1`.

## Troubleshooting Log

- **Missing Python on fresh nodes (`rc: 127`):** Diagnosed module execution failures on bare Ubuntu nodes lacking `/usr/bin/python3`; solved with an idempotent `ansible.builtin.raw` bootstrap task guarded by `test -e /usr/bin/python3` and `changed_when`.
- **SSH & privilege escalation errors:** Verified stopped-container `UNREACHABLE` (`Connection refused`) and wrong-user `Permission denied (publickey)` failures using `ansible -vvv` SSH command inspection.
- **Malformed sudoers & invalid Nginx port changes:** Verified `ansible.builtin.copy` `validate` rolls back invalid sudoers syntax before installation, and confirmed chained handlers stop invalid `nginx_listen_port` rollouts before reloading Nginx or touching subsequent rolling batches.
- **Lab document syntax & command typos:** Normalized extracted lab snippets with proper YAML list dashes (`-`), consistent variable/attribute names, clean shell quoting/pipes, and valid flags (`--syntax-check`, `--list-tags`, `--check --diff`, `--limit`).
