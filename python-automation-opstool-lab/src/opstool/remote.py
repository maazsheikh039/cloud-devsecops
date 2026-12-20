"""Remote SSH automation with paramiko (low level) and fabric (high level)."""
import json
import logging
import shlex
from pathlib import Path
import click
import paramiko
from fabric import Connection

log = logging.getLogger(__name__)

def find_host(cfg: dict, name: str) -> dict:
    for h in cfg["ssh"]["hosts"]:
        if h["name"] == name:
            return h
    known = ", ".join(h["name"] for h in cfg["ssh"]["hosts"]) or "(none)"
    raise click.ClickException(f"unknown host '{name}'; known hosts: {known}")

# --- paramiko ---
def run_paramiko(h: dict, command: str, timeout: int = 10) -> tuple[int, str, str]:
    """Run one command; return (exit_code, stdout, stderr). Unknown host keys are rejected."""
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    known_hosts = Path("~/.ssh/known_hosts").expanduser()
    if known_hosts.is_file():
        client.load_host_keys(str(known_hosts))
    client.set_missing_host_key_policy(paramiko.RejectPolicy())
    try:
        client.connect(
            hostname=h["host"],
            port=h.get("port", 22),
            username=h["user"],
            key_filename=str(Path(h["key"]).expanduser()),
            look_for_keys=False,
            allow_agent=False,
            timeout=timeout,
        )
        log.info("running on %s@%s:%s: %s", h["user"], h["host"], h.get("port", 22), command)
        _, stdout, stderr = client.exec_command(command, timeout=timeout)
        out = stdout.read().decode(errors="replace")
        err = stderr.read().decode(errors="replace")
        rc = stdout.channel.recv_exit_status()
        return rc, out, err
    finally:
        client.close()

# --- fabric ---
def connection(h: dict) -> Connection:
    return Connection(
        host=h["host"],
        user=h["user"],
        port=h.get("port", 22),
        connect_timeout=10,
        connect_kwargs={
            "key_filename": str(Path(h["key"]).expanduser()),
            "look_for_keys": False,
            "allow_agent": False,
        },
    )

FACT_COMMANDS = {
    "hostname": "hostname",
    "kernel": "uname -r",
    "os": '. /etc/os-release && echo "$PRETTY_NAME"',
    "disk_root_pct": "df -P / | awk 'NR==2 {print $5}'",
    "load_1m": "cut -d' ' -f1 /proc/loadavg",
}

def gather_facts(c: Connection) -> dict:
    facts = {}
    for key, cmd in FACT_COMMANDS.items():
        r = c.run(cmd, hide=True, warn=True)
        facts[key] = r.stdout.strip() if r.ok else f"ERROR rc={r.exited}"
    return facts

@click.group("remote")
def remote_group():
    """Run tasks on remote hosts over SSH."""

@remote_group.command("run")
@click.argument("name")
@click.argument("command")
@click.pass_context
def remote_run(ctx, name, command):
    """Run COMMAND on host NAME (paramiko); exit with the remote exit code."""
    h = find_host(ctx.obj, name)
    try:
        rc, out, err = run_paramiko(h, command)
    except paramiko.AuthenticationException as exc:
        raise click.ClickException(f"authentication failed for {h['user']}@{h['host']}:{h['port']}: {exc}")
    except paramiko.SSHException as exc:
        raise click.ClickException(f"SSH error: {exc}")
    except OSError as exc:
        raise click.ClickException(f"cannot connect to {h['host']}:{h['port']}: {exc}")
    click.echo(out, nl=False)
    if err:
        click.echo(err, err=True, nl=False)
    if rc:
        log.warning("remote command exited with %d", rc)
        ctx.exit(rc)

@remote_group.command("facts")
@click.option("--host", "names", multiple=True, help="Limit to host NAME (repeatable).")
@click.pass_obj
def remote_facts(cfg, names):
    """Gather facts from hosts (fabric) and print JSON."""
    hosts = [find_host(cfg, n) for n in names] if names else cfg["ssh"]["hosts"]
    result = {}
    for h in hosts:
        try:
            with connection(h) as c:
                result[h["name"]] = gather_facts(c)
        except Exception as exc:
            log.error("facts failed for %s: %s", h["name"], exc)
            result[h["name"]] = {"error": str(exc)}
    click.echo(json.dumps(result, indent=2))

@remote_group.command("push-report")
@click.argument("report", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--host", "name", default=None, help="Single host NAME (default: all).")
@click.pass_obj
def remote_push_report(cfg, report, name):
    """Upload REPORT to ~/reports/ on the host(s) using SFTP (fabric)."""
    hosts = [find_host(cfg, name)] if name else cfg["ssh"]["hosts"]
    for h in hosts:
        with connection(h) as c:
            c.run("mkdir -p reports", hide=True)
            c.put(str(report), remote=f"reports/{report.name}")
            r = c.run(f"ls -l reports/{shlex.quote(report.name)}", hide=True)
            click.echo(f"{h['name']}: {r.stdout.strip()}")
