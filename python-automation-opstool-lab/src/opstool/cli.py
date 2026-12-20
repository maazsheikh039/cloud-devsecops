"""opstool command-line entry point (click)."""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
import click
import yaml
from opstool import __version__, logparser, report
from opstool.config import ConfigError, load_config
from opstool.logsetup import setup_logging

log = logging.getLogger("opstool")

@click.group()
@click.option(
    "--config",
    "config_path",
    envvar="OPSTOOL_CONFIG",
    default="config.yaml",
    show_default=True,
    type=click.Path(dir_okay=False),
    help="YAML config file (env: OPSTOOL_CONFIG).",
)
@click.option(
    "--log-level",
    type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR"], case_sensitive=False),
    default=None,
    help="Override logging.level from config.",
)
@click.version_option(__version__, prog_name="opstool")
@click.pass_context
def cli(ctx, config_path, log_level):
    """opstool - DevSysOps automation toolkit."""
    try:
        cfg = load_config(config_path)
    except ConfigError as exc:
        raise click.ClickException(str(exc))
    setup_logging(
        log_level or cfg["logging"].get("level", "INFO"),
        cfg["logging"].get("file"),
    )
    ctx.obj = cfg

@cli.group("config")
def config_group():
    """Inspect configuration."""

@config_group.command("show")
@click.pass_obj
def config_show(cfg):
    """Print the effective configuration as YAML."""
    click.echo(yaml.safe_dump(cfg, sort_keys=False), nl=False)

def _resolve_logfile(cfg, logfile):
    path = Path(logfile) if logfile else Path(cfg["logs"]["default_file"])
    if not path.is_file():
        raise click.ClickException(f"log file not found: {path}")
    return path

def _summarize_file(cfg, path, top=None):
    summary = logparser.summarize(
        path.read_text(encoding="utf-8").splitlines(),
        top or cfg["logs"]["top"],
    )
    log.info("parsed %d/%d lines from %s", summary["parsed"], summary["total_lines"], path)
    return summary

@cli.group("logs")
def logs_group():
    """Parse and report on access logs."""

@logs_group.command("summary")
@click.argument("logfile", required=False, type=click.Path(dir_okay=False))
@click.option("--top", type=click.IntRange(min=1), default=None, help="Top-N size.")
@click.option(
    "--format",
    "fmt",
    type=click.Choice(["text", "json"]),
    default="text",
    show_default=True,
)
@click.option(
    "--fail-on-error-rate",
    type=float,
    default=None,
    metavar="PCT",
    help="Exit with status 3 if the 5xx rate is above PCT.",
)
@click.pass_context
def logs_summary(ctx, logfile, top, fmt, fail_on_error_rate):
    """Summarise LOGFILE (default: logs.default_file)."""
    cfg = ctx.obj
    path = _resolve_logfile(cfg, logfile)
    summary = _summarize_file(cfg, path, top)
    if fmt == "json":
        click.echo(json.dumps(summary, indent=2))
    else:
        click.echo(logparser.format_text(summary, str(path)))
    if fail_on_error_rate is not None and summary["error_rate_5xx"] > fail_on_error_rate:
        log.error("5xx rate %.2f%% exceeds %.2f%%", summary["error_rate_5xx"], fail_on_error_rate)
        ctx.exit(3)

@logs_group.command("report")
@click.argument("logfile", required=False, type=click.Path(dir_okay=False))
@click.option(
    "--output",
    "-o",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="Output HTML file (default: <report_dir>/report-<timestamp>.html).",
)
@click.pass_obj
def logs_report(cfg, logfile, output):
    """Render an HTML report for LOGFILE and print its path."""
    path = _resolve_logfile(cfg, logfile)
    summary = _summarize_file(cfg, path)
    html = report.render_report(summary, path, cfg["logs"]["alert_threshold"])
    if output is None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        output = Path(cfg["logs"]["report_dir"]) / f"report-{stamp}.html"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8")
    log.info("report written to %s", output)
    click.echo(str(output))

# api (Task 4)
from opstool.api import api_group  # noqa: E402
cli.add_command(api_group)

# remote (Task 5)
from opstool.remote import remote_group  # noqa: E402
cli.add_command(remote_group)

# docker (Task 6)
from opstool.dockerctl import docker_group  # noqa: E402
cli.add_command(docker_group)
