import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge


def chronological_forecast(
    frame: pd.DataFrame,
    horizon: int = 7,
    test_size: int = 7,
    random_state: int = 42,
) -> dict:
    data = frame.copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"], errors="coerce", utc=True)
    data["energy_kwh"] = pd.to_numeric(data["energy_kwh"], errors="coerce")
    data = data.dropna(subset=["timestamp", "energy_kwh"]).sort_values("timestamp")
    daily = data.set_index("timestamp").resample("1D")["energy_kwh"].sum().fillna(0)

    if len(daily) < 3:
        raise ValueError("At least three chronological daily observations are required")
    test_size = min(test_size, max(1, len(daily) - 2))
    train = daily.iloc[:-test_size]
    test = daily.iloc[-test_size:]

    train_x = np.arange(len(train), dtype=float).reshape(-1, 1)
    test_x = np.arange(len(train), len(daily), dtype=float).reshape(-1, 1)
    model = Ridge(alpha=1.0)
    model.fit(train_x, train.to_numpy())
    predicted = model.predict(test_x)

    future_x = np.arange(len(daily), len(daily) + horizon, dtype=float).reshape(-1, 1)
    future_values = model.predict(future_x)
    future_dates = pd.date_range(daily.index[-1] + pd.Timedelta(days=1), periods=horizon, freq="1D")

    return {
        "actual": [float(value) for value in test.to_numpy()],
        "predicted": [float(value) for value in predicted],
        "test_dates": [timestamp.isoformat() for timestamp in test.index],
        "future_dates": [timestamp.isoformat() for timestamp in future_dates],
        "future_predictions": [float(max(value, 0)) for value in future_values],
    }
