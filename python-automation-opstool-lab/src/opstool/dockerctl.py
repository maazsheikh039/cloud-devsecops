"""Docker management through the Docker Engine API (docker SDK) and the CLI (subprocess)."""
import json
import logging
import subprocess
import click
import docker
from docker.errors import APIError, DockerException, NotFound
from opstool import logparser

log = logging.getLogger(__name__)

WEB_NAME = "opstool-web"
WEB_IMAGE = "nginx:1.25-alpine"
SECOND = 1000_000_000  # Docker healthcheck durations are in nanoseconds

def get_client() -> docker.DockerClient:
    try:
        client = docker.from_env(timeout=30)
        client.ping()
        return client
    except DockerException as exc:
        raise click.ClickException(
            f"cannot reach the Docker daemon: {exc}. "
            "Is Docker running and is your user in the 'docker' group?"
        )

def managed_filter(cfg: dict) -> dict:
    return {"label": cfg["docker"]["label"]}

def health_of(container) -> str:
    return container.attrs.get("State", {}).get("Health", {}).get("Status", "none")

@click.group("docker")
def docker_group():
    """Manage containers through the Docker Engine API."""

@docker_group.command("info")
def docker_info():
    """Compare the Engine version via the SDK and via the docker CLI (subprocess)."""
    client = get_client()
    sdk_version = client.version()["Version"]
    try:
        proc = subprocess.run(
            ["docker", "version", "--format", "{{.Server.Version}}"],
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
        )
        cli_version = proc.stdout.strip()
    except FileNotFoundError:
        cli_version = "docker CLI not installed"
    except subprocess.CalledProcessError as exc:
        cli_version = f"error (rc={exc.returncode}): {exc.stderr.strip()}"
    except subprocess.TimeoutExpired:
        cli_version = "timed out"
    click.echo(f"Engine version (SDK): {sdk_version}")
    click.echo(f"Engine version (CLI): {cli_version}")
    click.echo(f"Containers running: {client.info()['ContainersRunning']}")

@docker_group.command("ps")
@click.option("--all", "show_all", is_flag=True, help="Include stopped containers.")
@click.option("--managed", is_flag=True, help="Only containers carrying the opstool label.")
@click.pass_obj
def docker_ps(cfg, show_all, managed):
    """List containers with status and health."""
    client = get_client()
    filters = managed_filter(cfg) if managed else None
    containers = client.containers.list(all=show_all, filters=filters)
    click.echo(f"{'NAME':<20} {'IMAGE':<34} {'STATUS':<10} HEALTH")
    for c in containers:
        click.echo(f"{c.name:<20} {c.attrs['Config']['Image']:<34} {c.status:<10} {health_of(c)}")

@docker_group.command("deploy-web")
@click.option("--port", default=8081, show_default=True, help="Host port on 127.0.0.1.")
@click.pass_obj
def deploy_web(cfg, port):
    """Idempotently deploy the managed nginx container."""
    client = get_client()
    key, _, value = cfg["docker"]["label"].partition("=")
    try:
        c = client.containers.get(WEB_NAME)
        if c.status != "running":
            log.info("starting existing container %s (was %s)", WEB_NAME, c.status)
            c.start()
        click.echo(f"{WEB_NAME} already exists (status was {c.status})")
        return
    except NotFound:
        pass
    log.info("pulling %s", WEB_IMAGE)
    client.images.pull(WEB_IMAGE)
    c = client.containers.run(
        WEB_IMAGE,
        name=WEB_NAME,
        detach=True,
        labels={key: value},
        ports={"80/tcp": ("127.0.0.1", port)},
        healthcheck={
            "test": ["CMD", "wget", "-q", "-O", "/dev/null", "http://127.0.0.1/"],
            "interval": 5 * SECOND,
            "timeout": 3 * SECOND,
            "retries": 3,
        },
    )
    click.echo(f"started {c.name} ({c.short_id}) on http://127.0.0.1:{port}/")

@docker_group.command("logs-summary")
@click.argument("name")
@click.option("--tail", default=1000, show_default=True)
@click.option("--format", "fmt", type=click.Choice(["text", "json"]), default="text")
@click.pass_obj
def logs_summary(cfg, name, tail, fmt):
    """Parse the access log (stdout) of container NAME."""
    client = get_client()
    try:
        c = client.containers.get(name)
    except NotFound:
        raise click.ClickException(f"no such container: {name}")
    raw = c.logs(stdout=True, stderr=False, tail=tail).decode("utf-8", errors="replace")
    summary = logparser.summarize(raw.splitlines(), cfg["logs"]["top"])
    if fmt == "json":
        click.echo(json.dumps(summary, indent=2))
    else:
        click.echo(logparser.format_text(summary, f"container:{name}"))

@docker_group.command("restart-unhealthy")
@click.option("--dry-run", is_flag=True, help="Only report what would be restarted.")
@click.pass_obj
def restart_unhealthy(cfg, dry_run):
    """Self-heal managed containers that are stopped or unhealthy."""
    client = get_client()
    checked = restarted = 0
    for c in client.containers.list(all=True, filters=managed_filter(cfg)):
        checked += 1
        c.reload()
        status, health = c.status, health_of(c)
        if status == "running" and health != "unhealthy":
            click.echo(f"OK {c.name} (status={status}, health={health})")
            continue
        if dry_run:
            click.echo(f"WOULD RESTART {c.name} (status={status}, health={health})")
            continue
        try:
            if status == "running":
                c.restart(timeout=10)
            else:
                c.start()
            restarted += 1
            click.echo(f"RESTARTED {c.name} (status={status}, health={health})")
        except APIError as exc:
            log.error("failed to restart %s: %s", c.name, exc)
    click.echo(f"checked {checked} container(s), restarted {restarted}")
