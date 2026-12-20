from flask import Blueprint, current_app, render_template
from .extensions import db
from .models import Item

views_bp = Blueprint("views", __name__)

@views_bp.get("/report")
def report():
    items = db.session.execute(db.select(Item).order_by(Item.id)).scalars().all()
    return render_template(
        "report.html",
        items=items,
        total=sum(i.quantity for i in items),
        threshold=current_app.config["LOW_STOCK_THRESHOLD"],
    )
