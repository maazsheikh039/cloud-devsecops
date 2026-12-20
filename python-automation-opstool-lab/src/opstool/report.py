"""Render summaries into HTML reports with Jinja2."""
from datetime import datetime, timezone
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, StrictUndefined

TEMPLATE_DIR = Path(__file__).parent / "templates"

def render_report(
    summary: dict,
    source,
    threshold: float,
    template: str = "report.html.j2",
) -> str:
    env = Environment(
        loader=FileSystemLoader(TEMPLATE_DIR),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return env.get_template(template).render(
        summary=summary,
        source=str(source),
        threshold=threshold,
        generated=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    )
