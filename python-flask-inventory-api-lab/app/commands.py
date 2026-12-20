import click
from .extensions import db
from .models import Item

SAMPLE_ITEMS = [
    {"name": "ThinkPad T14", "category": "laptops", "quantity": 12, "location": "Store A"},
    {"name": "Dell 24in Monitor", "category": "displays", "quantity": 3, "location": "Store A"},
    {"name": "Cisco 2960 Switch", "category": "network", "quantity": 2, "location": "Server Room"},
    {"name": "Cat6 Cable 2m", "category": "network", "quantity": 140, "location": "Store B"},
    {"name": "USB-C Dock", "category": "accessories", "quantity": 0, "location": "Store B"},
]

def register_commands(app):
    @app.cli.command("init-db")
    def init_db():
        """Create all database tables (safe to run repeatedly)."""
        db.create_all()
        click.echo("Initialized the database.")

    @app.cli.command("seed-db")
    def seed_db():
        """Insert sample items that do not already exist."""
        added = 0
        for data in SAMPLE_ITEMS:
            exists = db.session.execute(
                db.select(Item).filter_by(name=data["name"])
            ).scalar_one_or_none()
            if exists is None:
                db.session.add(Item(**data))
                added += 1
        db.session.commit()
        click.echo(f"Seeded {added} item(s).")
