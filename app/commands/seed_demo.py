"""Demo data for lectures: cupcakes, prediction models, predictions, and a sales history for charts.

Run with: flask --app run seed-demo   (or seed-demo.ps1 / seed-demo.sh in Docker)
Running it again adds only what is missing, so it is safe to repeat.
"""
import random
from datetime import date, timedelta
from decimal import Decimal

import click
from flask.cli import with_appcontext

from ..models import Cupcake, CupcakeType, Plan, Prediction, PredictionModel, Sales, Store, User
from ..models.base import db
from ..services.forecast import recommended_quantity

# (name, type, description); types and stores come from the seed migrations
CUPCAKES = [
    ("Vanilla Bean", "Classic", "Vanilla sponge with vanilla bean buttercream"),
    ("Double Chocolate", "Classic", "Chocolate sponge with chocolate ganache"),
    ("Blueberry Oat", "Vegan", "Blueberries, oat milk and a crumble top"),
    ("Almond Cloud", "Gluten-free", "Almond flour sponge with whipped cream"),
    ("Gingerbread", "Seasonal", "Ginger, cinnamon and cream cheese frosting"),
]

# (cupcake, store, model name, d, σ, c, p, s)
PREDICTION_MODELS = [
    ("Vanilla Bean", "Riga Centre", "Case 3", 150, 30, "10", "15", "2"),  # lecture example: bake 141
    ("Vanilla Bean", "Āgenskalns", "Weekday", 90, 20, "10", "15", "2"),
    ("Double Chocolate", "Riga Centre", "High margin", 120, 25, "10", "25", "2"),  # CR > 0.5: bake more
    ("Double Chocolate", "Āgenskalns", "Slide 9", 150, 30, "20", "30", "5"),  # lecture example: bake 142
    ("Blueberry Oat", "Āgenskalns", "Weekday", 60, 15, "12", "18", "3"),
    ("Almond Cloud", "Riga Centre", "Weekday", 40, 10, "14", "20", "4"),
    ("Gingerbread", "Riga Centre", "Christmas", 80, 35, "9", "16", "1"),
    ("Gingerbread", "Āgenskalns", "Christmas", 50, 20, "6", "16", "1"),  # CR > 0.5: bake more
]

# Predictions for today and the next days (no plans yet: they are confirmed in the app)
PREDICTION_DAYS = 7
# Past days with a full history: prediction, confirmed plan and sales
HISTORY_DAYS = 28
# Who confirms the demo plans (profile seeded by migration 0002)
PLAN_USER_EMAIL = "user1@example.com"
# Demand on Saturday and Sunday is higher than the models expect, so the charts show where they miss
WEEKEND_DEMAND = 1.25


@click.command("seed-demo")
@with_appcontext
def seed_demo():
    """Adds demo cupcakes, prediction models, predictions and a sales history (only the missing ones)."""
    types = {t.name: t for t in CupcakeType.query.all()}
    stores = {s.name: s for s in Store.query.all()}
    user = User.find_by_email(PLAN_USER_EMAIL)
    added = {"cupcakes": 0, "prediction models": 0, "predictions": 0, "plans": 0, "sales": 0}

    cupcakes = {}
    for name, type_name, description in CUPCAKES:
        cupcake = Cupcake.query.filter_by(name=name).first()
        if cupcake is None:
            cupcake = Cupcake(name=name, cupcake_type=types[type_name], description=description)
            db.session.add(cupcake)
            added["cupcakes"] += 1
        cupcakes[name] = cupcake
    db.session.flush()

    today = date.today()
    history = [today - timedelta(days=i) for i in range(HISTORY_DAYS, 0, -1)]
    upcoming = [today + timedelta(days=i) for i in range(PREDICTION_DAYS)]

    for cupcake_name, store_name, model_name, d, sd, c, p, s in PREDICTION_MODELS:
        cupcake, store = cupcakes[cupcake_name], stores[store_name]
        model = PredictionModel.query.filter_by(cupcake_id=cupcake.id, store_id=store.id, name=model_name).first()
        if model is None:
            model = PredictionModel(name=model_name, cupcake=cupcake, store=store,
                                    average_demand=d, demand_std_dev=sd, production_cost=Decimal(c),
                                    selling_price=Decimal(p), salvage_value=Decimal(s))
            db.session.add(model)
            db.session.flush()
            added["prediction models"] += 1

        quantity = recommended_quantity(model.average_demand, model.demand_std_dev, model.critical_ratio)
        predictions = {row.date: row for row in Prediction.query.filter_by(prediction_model_id=model.id)}
        for day in history + upcoming:
            if day not in predictions:
                predictions[day] = Prediction(prediction_model=model, date=day, recommended_quantity=quantity)
                db.session.add(predictions[day])
                added["predictions"] += 1

        if user is not None:
            for day in history:
                _add_history_day(model, predictions[day], day, user, added)

    db.session.commit()
    click.echo("Added " + ", ".join(f"{count} {what}" for what, count in added.items()) + ".")
    if user is None:
        click.echo(f"No plans and sales: the profile {PLAN_USER_EMAIL} does not exist.")


def _add_history_day(model, prediction, day, user, added):
    """A confirmed plan and the day's sales for a past day, unless the cupcake already has a plan that day."""
    plan = Plan.query.filter_by(cupcake_id=model.cupcake_id, store_id=model.store_id, date=day).first()
    # The same model and day always get the same numbers, so repeated runs and other databases agree
    rng = random.Random(f"{model.cupcake.name}|{model.store.name}|{day.isoformat()}")
    if plan is None:
        # The baker usually bakes the recommended number, sometimes a few more or fewer
        baked = max(0, prediction.recommended_quantity + rng.choice([0, 0, 0, -5, 5, -10, 10]))
        plan = Plan(date=day, cupcake=model.cupcake, store=model.store, prediction=prediction,
                    quantity_confirmed=baked, confirmed_by=user)
        db.session.add(plan)
        added["plans"] += 1
    if plan.sales is None:
        # Demand of the day: normal distribution around d (higher at weekends); never more than was baked
        mean = model.average_demand * (WEEKEND_DEMAND if day.weekday() >= 5 else 1)
        demand = max(0, round(rng.gauss(mean, model.demand_std_dev)))
        sold = min(demand, plan.quantity_confirmed)
        db.session.add(Sales(plan=plan, date=day, quantity_sold=sold, revenue=sold * model.selling_price))
        added["sales"] += 1
