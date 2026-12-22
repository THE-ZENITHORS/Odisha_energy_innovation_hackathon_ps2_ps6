import numpy as np
import pandas as pd


def zscore_anomaly_detection(
    frame: pd.DataFrame,
    threshold: float = 3.0,
) -> pd.DataFrame:
    data = frame.copy()
    required = {"meter_id", "timestamp", "energy_kwh"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    data["timestamp"] = pd.to_datetime(data["timestamp"], errors="coerce", utc=True)
    data["energy_kwh"] = pd.to_numeric(data["energy_kwh"], errors="coerce")
    data = data.dropna(subset=["meter_id", "timestamp", "energy_kwh"])
    data["hour"] = data["timestamp"].dt.hour

    sufficient = data.groupby(["meter_id", "hour"])["energy_kwh"].transform("count") >= 3
    grouped = data.groupby(["meter_id", "hour"])["energy_kwh"]
    hour_mean = grouped.transform("mean")
    hour_std = grouped.transform("std").fillna(0)
    overall_mean = data.groupby("meter_id")["energy_kwh"].transform("mean")
    overall_std = data.groupby("meter_id")["energy_kwh"].transform("std").fillna(0)

    expected = np.where(sufficient, hour_mean, overall_mean)
    standard_deviation = np.where(sufficient, hour_std, overall_std)
    standard_deviation = np.where(standard_deviation <= 0, 1e-9, standard_deviation)
    z_scores = (data["energy_kwh"].to_numpy() - expected) / standard_deviation
    data["expected_consumption"] = expected
    data["z_score"] = z_scores

    anomalies = data.loc[np.abs(z_scores) > threshold].copy()
    anomalies["anomaly_category"] = np.where(anomalies["z_score"] > 0, "high_consumption", "low_consumption")
    anomalies["severity"] = np.select(
        [np.abs(anomalies["z_score"]) >= 5, np.abs(anomalies["z_score"]) >= 4],
        ["high", "medium"],
        default="low",
    )
    anomalies["detection_explanation"] = (
        "Absolute Z-Score exceeds the configured threshold of "
        + str(threshold)
        + "; this is an analytical observation, not confirmed theft or tampering."
    )
    return anomalies[
        ["meter_id", "timestamp", "energy_kwh", "expected_consumption", "z_score",
         "anomaly_category", "severity", "detection_explanation"]
    ].rename(columns={"energy_kwh": "recorded_consumption"})
