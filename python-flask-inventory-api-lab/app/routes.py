from flask import Blueprint, abort, current_app, jsonify, request, url_for
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError
from .extensions import db
from .models import Item

api_bp = Blueprint("api", __name__, url_prefix="/api")

ALLOWED_FIELDS = {"name", "category", "quantity", "location"}

def get_json_body():
    """Return the request JSON as a dict, or abort with 400."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(
            400,
            description="Request body must be a JSON object sent with Content-Type: application/json",
        )
    return data

def validate_payload(data):
    """Return a dict of field -> error message. Empty dict means valid."""
    errors = {}
    unknown = set(data) - ALLOWED_FIELDS
    if unknown:
        errors["unknown_fields"] = sorted(unknown)

    name = data.get("name")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
        errors["name"] = "must be a non-empty string of at most 80 characters"

    qty = data.get("quantity")
    if isinstance(qty, bool) or not isinstance(qty, int) or qty < 0:
        errors["quantity"] = "must be an integer >= 0"

    for field, maxlen in (("category", 40), ("location", 80)):
        if field in data:
            value = data[field]
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > maxlen:
                errors[field] = f"must be a non-empty string of at most {maxlen} characters"

    return errors

def validation_error(errors):
    return jsonify(error="Validation failed", details=errors, status=422), 422

def conflict(name):
    return jsonify(error="Conflict", message=f"Item '{name}' already exists", status=409), 409

@api_bp.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        db_state = "ok"
        code = 200
    except OperationalError:
        current_app.logger.exception("Database health check failed")
        db_state = "unavailable"
        code = 503
    return jsonify(
        status="ok" if code == 200 else "degraded",
        database=db_state,
        version=current_app.config["APP_VERSION"],
    ), code

@api_bp.get("/items")
def list_items():
    query = db.select(Item).order_by(Item.id)
    category = request.args.get("category")
    if category:
        query = query.where(Item.category == category)
    items = db.session.execute(query).scalars().all()
    return jsonify(count=len(items), items=[i.to_dict() for i in items])

@api_bp.get("/items/<int:item_id>")
def get_item(item_id):
    item = db.get_or_404(Item, item_id, description=f"Item {item_id} not found")
    return jsonify(item.to_dict())

@api_bp.post("/items")
def create_item():
    data = get_json_body()
    errors = validate_payload(data)
    if errors:
        return validation_error(errors)

    name = data["name"].strip()
    item = Item(
        name=name,
        quantity=data["quantity"],
        category=data.get("category", "general").strip(),
        location=data.get("location", "unassigned").strip(),
    )
    db.session.add(item)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return conflict(name)

    current_app.logger.info("Created item id=%s name=%s", item.id, name)
    response = jsonify(item.to_dict())
    response.status_code = 201
    response.headers["Location"] = url_for("api.get_item", item_id=item.id)
    return response

@api_bp.put("/items/<int:item_id>")
def update_item(item_id):
    item = db.get_or_404(Item, item_id, description=f"Item {item_id} not found")
    data = get_json_body()
    errors = validate_payload(data)
    if errors:
        return validation_error(errors)

    name = data["name"].strip()
    item.name = name
    item.quantity = data["quantity"]
    item.category = data.get("category", item.category).strip()
    item.location = data.get("location", item.location).strip()
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return conflict(name)

    current_app.logger.info("Updated item id=%s", item_id)
    return jsonify(item.to_dict()), 200

@api_bp.delete("/items/<int:item_id>")
def delete_item(item_id):
    item = db.get_or_404(Item, item_id, description=f"Item {item_id} not found")
    db.session.delete(item)
    db.session.commit()
    current_app.logger.info("Deleted item id=%s", item_id)
    return "", 204
