from datetime import date, timedelta

from flask import jsonify, request
from sqlalchemy.orm import joinedload

from ..models import Cupcake, Plan, PredictionModel, Store
from ..models.base import db
from ..services.token_auth import api_login_required
from . import api_bp

# Days of history for the chart, unless ?days= asks for another number
HISTORY_DAYS = 28
MAX_HISTORY_DAYS = 365


@api_bp.get("/prediction-models")
@api_login_required
def prediction_models():
    models = (
        PredictionModel.query
        .options(joinedload(PredictionModel.cupcake), joinedload(PredictionModel.store))
        .join(PredictionModel.cupcake).join(PredictionModel.store)
        .order_by(Cupcake.name.asc(), Store.name.asc(), PredictionModel.name.asc())
        .all()
    )
    return jsonify([prediction_model_json(m) for m in models])



@api_bp.get("/prediction-models/<uuid:model_id>/history")
@api_login_required
def prediction_model_history(model_id):
    """Chart data: recommended, baked (confirmed plan) and sold cupcakes per day,
    for the model's cupcake at its store, for the last days up to today (oldest first)."""
    model = db.get_or_404(PredictionModel, model_id,
                          options=[joinedload(PredictionModel.cupcake), joinedload(PredictionModel.store)])
    # Not request.args.get(type=int): that would silently use the default for "?days=abc"
    text = request.args.get("days", str(HISTORY_DAYS))
    days = int(text) if text.isascii() and text.isdigit() else None
    if days is None or not 1 <= days <= MAX_HISTORY_DAYS:
        return jsonify(errors={"days": f"Use a whole number of days from 1 to {MAX_HISTORY_DAYS}."}), 400

    today = date.today()
    # Plans of any model for this cupcake and store: there is one plan per cupcake, store and date
    plans = (
        Plan.query
        .options(joinedload(Plan.prediction), joinedload(Plan.sales))
        .filter(Plan.cupcake_id == model.cupcake_id, Plan.store_id == model.store_id,
                Plan.date.between(today - timedelta(days=days), today))
        .order_by(Plan.date.asc())
        .all()
    )
    return jsonify({
        "prediction_model": {"id": str(model.id), "name": model.name},
        "cupcake": {"id": str(model.cupcake.id), "name": model.cupcake.name},
        "store": {"id": str(model.store.id), "name": model.store.name},
        "days": [
            {
                "date": plan.date.isoformat(),
                "recommended": plan.prediction.recommended_quantity,
                "baked": plan.quantity_confirmed,
                # None until the day's sales are recorded
                "sold": plan.sales.quantity_sold if plan.sales else None,
            }
            for plan in plans
        ],
    })


def prediction_model_json(model):
    # Money is stored as Decimal; JSON numbers are enough for showing it in the apps
    return {
        "id": str(model.id),
        "name": model.name,
        "cupcake": {"id": str(model.cupcake.id), "name": model.cupcake.name},
        "store": {"id": str(model.store.id), "name": model.store.name},
        "average_demand": model.average_demand,
        "demand_std_dev": model.demand_std_dev,
        "production_cost": float(model.production_cost),
        "selling_price": float(model.selling_price),
        "salvage_value": float(model.salvage_value),
        "critical_ratio": model.critical_ratio,
    }
