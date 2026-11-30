from datetime import date, timedelta

from app.commands.seed_demo import CUPCAKES, HISTORY_DAYS, PREDICTION_DAYS, PREDICTION_MODELS
from app.models import Cupcake, Plan, Prediction, PredictionModel, Sales, Store


def _run(app):
    result = app.test_cli_runner().invoke(args=["seed-demo"])
    assert result.exit_code == 0, result.output
    return result.output


def _case_3():
    return (PredictionModel.query.join(PredictionModel.cupcake).join(PredictionModel.store)
            .filter(Cupcake.name == "Vanilla Bean", Store.name == "Riga Centre",
                    PredictionModel.name == "Case 3").one())


def test_seed_demo_adds_data_and_can_run_again(app):
    first = _run(app)
    assert first.startswith("Added ")

    with app.app_context():
        names = [name for name, _, _ in CUPCAKES]
        assert Cupcake.query.filter(Cupcake.name.in_(names)).count() == len(CUPCAKES)

        models = PredictionModel.query.filter(PredictionModel.cupcake.has(Cupcake.name.in_(names))).count()
        assert models == len(PREDICTION_MODELS)

        # History days plus today and the next days
        predictions = Prediction.query.filter_by(prediction_model_id=_case_3().id).all()
        assert len(predictions) == HISTORY_DAYS + PREDICTION_DAYS
        assert min(p.date for p in predictions) == date.today() - timedelta(days=HISTORY_DAYS)
        assert max(p.date for p in predictions) == date.today() + timedelta(days=PREDICTION_DAYS - 1)
        # The lecture example: bake 141
        assert {p.recommended_quantity for p in predictions} == {141}

    # Running it again adds nothing
    assert _run(app) == "Added 0 cupcakes, 0 prediction models, 0 predictions, 0 plans, 0 sales.\n"


def test_seed_demo_sales_history(app):
    _run(app)
    with app.app_context():
        model = _case_3()
        plans = Plan.query.filter_by(cupcake_id=model.cupcake_id, store_id=model.store_id).all()
        history = [p for p in plans if p.date < date.today()]

        # A plan with sales for every past day, none for today or later
        assert len(history) == HISTORY_DAYS
        assert all(p.date < date.today() for p in plans if p.prediction.prediction_model_id == model.id)
        assert all(p.confirmed_by.email == "user1@example.com" for p in history)

        sales = Sales.query.filter(Sales.plan_id.in_([p.id for p in history])).all()
        assert len(sales) == HISTORY_DAYS
        for s in sales:
            # Never more than was baked; revenue at the model's selling price
            assert 0 <= s.quantity_sold <= s.plan.quantity_confirmed
            assert s.revenue == s.quantity_sold * model.selling_price
            assert s.date == s.plan.date
        # Demand varies: some days sell out, some leave cupcakes over
        assert any(s.quantity_sold == s.plan.quantity_confirmed for s in sales)
        assert any(s.quantity_sold < s.plan.quantity_confirmed for s in sales)
