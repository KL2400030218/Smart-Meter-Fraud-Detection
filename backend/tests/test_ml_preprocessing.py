import os
import sys
from datetime import datetime, timedelta, timezone

import pandas as pd

ML_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "ml"))
if ML_DIR not in sys.path:
    sys.path.insert(0, ML_DIR)

from preprocess import FEATURE_COLUMNS, build_features_single  # noqa: E402
from predict import load_artifacts  # noqa: E402

BASELINE = {
    "avg_consumption": 1.0,
    "avg_voltage": 230.0,
    "avg_current": 4.35,
    "avg_power_factor": 0.95,
}


def _make_history(timestamps, kwh=1.0):
    return pd.DataFrame([
        {
            "meter_id": "M1001",
            "timestamp": ts,
            "consumption_kwh": kwh,
            "voltage": 230.0,
            "current": 4.35,
            "power_factor": 0.95,
        }
        for ts in timestamps
    ])


def test_incomplete_history_under_24_readings():
    base = datetime(2025, 1, 30, 0, 0, tzinfo=timezone.utc)
    hist = _make_history([base + timedelta(hours=i) for i in range(5)], kwh=1.0)
    reading = {
        "meter_id": "M1001",
        "timestamp": datetime(2025, 1, 31, 10, 0, tzinfo=timezone.utc),
        "consumption_kwh": 1.0,
        "voltage": 230.0,
        "current": 4.35,
        "power_factor": 0.95,
    }
    feats = build_features_single(reading, hist, BASELINE)
    assert set(feats.keys()) == set(FEATURE_COLUMNS)
    assert feats["rolling_average"] == 1.0


def test_missing_readings_and_trailing_24_fallback():
    base = datetime(2025, 1, 29, 0, 0, tzinfo=timezone.utc)
    # 30 readings with gaps (every 2 hours for 60 hours -> spans multiple days)
    hist = _make_history([base + timedelta(hours=2 * i) for i in range(30)], kwh=1.0)
    reading = {
        "meter_id": "M1001",
        "timestamp": datetime(2025, 2, 1, 10, 0, tzinfo=timezone.utc),
        "consumption_kwh": 1.0,
        "voltage": 230.0,
        "current": 4.35,
        "power_factor": 0.95,
    }
    feats = build_features_single(reading, hist, BASELINE)
    # Trailing 24 readings * 1.0 kWh = 24.0 (not 1.0 from partial new date)
    assert feats["daily_consumption"] == 24.0


def test_out_of_order_and_mixed_timezones():
    base = datetime(2025, 1, 29, 0, 0, tzinfo=timezone.utc)
    ist = timezone(timedelta(hours=5, minutes=30))
    ts_list = [base + timedelta(hours=i) for i in range(25)]
    # Mix naive, UTC, and IST strings in reversed order
    mixed = [
        ts.astimezone(ist).isoformat() if i % 3 == 0
        else (ts.replace(tzinfo=None).isoformat() if i % 3 == 1 else ts.isoformat())
        for i, ts in enumerate(reversed(ts_list))
    ]
    hist = _make_history(mixed, kwh=1.2)
    reading = {
        "meter_id": "M1001",
        "timestamp": (base + timedelta(hours=25)).astimezone(ist).isoformat(),
        "consumption_kwh": 1.2,
        "voltage": 230.0,
        "current": 5.2,
        "power_factor": 0.95,
    }
    feats = build_features_single(reading, hist, BASELINE)
    assert abs(feats["rolling_average"] - 1.2) < 1e-6


def test_irregular_intervals_and_future_readings_excluded():
    base = datetime(2025, 1, 30, 0, 0, tzinfo=timezone.utc)
    # Irregular 30m/90m intervals before target
    past_ts = [base + timedelta(minutes=30 * i) for i in range(25)]
    target_ts = base + timedelta(hours=20)
    # Future readings with extreme kWh that must be excluded
    future_ts = [target_ts + timedelta(hours=1), target_ts + timedelta(hours=2)]

    hist_past = _make_history(past_ts, kwh=1.0)
    hist_future = _make_history(future_ts, kwh=99.0)
    hist_combined = pd.concat([hist_past, hist_future], ignore_index=True)

    reading = {
        "meter_id": "M1001",
        "timestamp": target_ts,
        "consumption_kwh": 1.0,
        "voltage": 230.0,
        "current": 4.35,
        "power_factor": 0.95,
    }
    feats_with_future = build_features_single(reading, hist_combined, BASELINE)
    feats_past_only = build_features_single(reading, hist_past, BASELINE)
    assert feats_with_future == feats_past_only


def test_ml_artifact_caching():
    model_dir = os.path.join(ML_DIR, "models")
    a1 = load_artifacts(model_dir)
    a2 = load_artifacts(model_dir)
    assert a1[0] is a2[0]
    assert a1[1] is a2[1]
