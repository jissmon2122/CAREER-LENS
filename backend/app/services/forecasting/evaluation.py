import math
from app.services.forecasting.forecasting_models import (
    BaselineNaiveModel,
    MovingAverageModel,
    LinearTrendModel,
    ExponentialSmoothingModel,
)


def _compute_metrics(actuals, preds, train_history):
    """Compute genuine MAE, RMSE, MAPE, sMAPE, and MASE (scaled against naive 1-step training MAE)."""
    n = len(actuals)
    if n == 0:
        return {"mae": None, "rmse": None, "mape": None, "smape": None, "mase": None}

    abs_errors = [abs(actuals[i] - preds[i]) for i in range(n)]
    sq_errors = [(actuals[i] - preds[i]) ** 2 for i in range(n)]
    pct_errors = [(abs(actuals[i] - preds[i]) / max(0.5, actuals[i])) * 100.0 for i in range(n)]
    smape_errors = [
        (200.0 * abs(actuals[i] - preds[i]) / (abs(actuals[i]) + abs(preds[i])))
        if (abs(actuals[i]) + abs(preds[i])) > 0 else 0.0
        for i in range(n)
    ]

    mae = sum(abs_errors) / n
    rmse = math.sqrt(sum(sq_errors) / n)
    mape = sum(pct_errors) / n
    smape = sum(smape_errors) / n

    # MASE denominator: mean absolute 1-step naive error on training history
    mase = None
    if train_history and len(train_history) >= 2:
        naive_diffs = [abs(train_history[i] - train_history[i - 1]) for i in range(1, len(train_history))]
        scale = sum(naive_diffs) / len(naive_diffs)
        if scale > 1e-9:
            mase = round(mae / scale, 3)

    return {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape": round(mape, 2),
        "smape": round(smape, 2),
        "mase": mase,
    }


class ModelEvaluator:
    """
    Chronological Time-Series Validation & Backtesting Engine (Module 4).
    Reports genuine MAE, RMSE, MAPE, sMAPE, and MASE on chronological holdouts.
    Never returns fabricated error metrics when historical observations are insufficient.
    """

    @classmethod
    def evaluate_and_select_best_model(cls, demand_rates, horizon=36, validation_window=6):
        n = len(demand_rates)

        if n < 6:
            fallback_model = BaselineNaiveModel().fit(demand_rates)
            return {
                "best_model_name": "Insufficient Data (Naive Fallback)",
                "best_model": fallback_model,
                "mae": None,
                "rmse": None,
                "mape": None,
                "smape": None,
                "mase": None,
                "reliability": "INSUFFICIENT_HISTORICAL_DATA",
                "status_message": "Not enough historical monthly observations (minimum 6 required) to produce reliable backtested error metrics.",
                "model_comparisons": [],
                "deep_learning_note": "Seasonal Holt-Winters and LSTM/GRU are skipped because available data lacks dense multi-year cycles (see docs/FORECAST_DATASET_AUDIT.md).",
            }

        test_size = min(validation_window, max(2, n // 4))
        train_data = demand_rates[:-test_size]
        actual_test = demand_rates[-test_size:]

        candidate_definitions = [
            ("Exponential Smoothing", lambda: ExponentialSmoothingModel(alpha=0.35, beta=0.15, phi=0.92)),
            ("Linear Regression", lambda: LinearTrendModel(dampening=0.96)),
            ("Moving Average", lambda: MovingAverageModel(window=6)),
            ("Naive Baseline", lambda: BaselineNaiveModel()),
        ]

        comparisons = []
        for name, factory in candidate_definitions:
            m = factory()
            m.fit(train_data)
            preds = m.predict(horizon=test_size)
            metrics = _compute_metrics(actual_test, preds, train_data)
            comparisons.append({"name": name, "factory": factory, **metrics})

        comparisons.sort(key=lambda x: x["mae"])
        best_entry = comparisons[0]

        final_model = best_entry["factory"]().fit(demand_rates)

        model_comparisons = [
            {
                "name": c["name"],
                "mae": c["mae"],
                "rmse": c["rmse"],
                "mape": c["mape"],
                "smape": c["smape"],
                "mase": c["mase"],
                "is_best": (c["name"] == best_entry["name"]),
            }
            for c in comparisons
        ]

        if n >= 24 and best_entry["mae"] < 4.0:
            reliability = "HIGH"
        elif n >= 12 and best_entry["mae"] < 8.0:
            reliability = "MODERATE"
        else:
            reliability = "LOW"

        return {
            "best_model_name": best_entry["name"],
            "best_model": final_model,
            "mae": best_entry["mae"],
            "rmse": best_entry["rmse"],
            "mape": best_entry["mape"],
            "smape": best_entry["smape"],
            "mase": best_entry["mase"],
            "reliability": reliability,
            "validation_points": test_size,
            "model_comparisons": model_comparisons,
            "deep_learning_note": "Seasonal Holt-Winters and LSTM/GRU are skipped because available data lacks dense multi-year cycles (see docs/FORECAST_DATASET_AUDIT.md).",
        }

    @classmethod
    def fit_and_predict_all_models(cls, demand_rates, horizon=36):
        """Fit all 4 models on full history and return forecast arrays."""
        models = {
            "Naive Baseline": BaselineNaiveModel(),
            "Moving Average": MovingAverageModel(window=6),
            "Linear Regression": LinearTrendModel(dampening=0.96),
            "Exponential Smoothing": ExponentialSmoothingModel(alpha=0.35, beta=0.15, phi=0.92),
        }
        results = {}
        for name, model in models.items():
            model.fit(demand_rates)
            preds, lower, upper = model.predict_with_intervals(horizon=horizon)
            results[name] = {
                "forecast_rates": preds,
                "lower_bounds": lower,
                "upper_bounds": upper,
            }
        return results
