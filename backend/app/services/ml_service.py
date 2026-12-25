"""
services/ml_service.py
=======================
Thin wrapper around the ml/ package (predict.py, preprocess.py) so the
FastAPI backend can score readings and read model metrics without
duplicating any ML logic. The exact same feature-engineering code used
in training (ml/train.py) is used here at serving time.
"""
import sys
import os
import json
import pandas as pd

# ml/ is a sibling directory of backend/ in the project root
ML_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "ml"))
sys.path.insert(0, ML_DIR)

from predict import predict_reading, load_artifacts, risk_level_from_score  # noqa: E402


class MLService:
    def __init__(self, model_dir: str = None):
        self.model_dir = model_dir or os.path.join(ML_DIR, "models")

    def score_reading(self, reading: dict, history_df: pd.DataFrame, meter_id: str) -> dict:
        return predict_reading(reading, history_df, meter_id, model_dir=self.model_dir)

    def get_metrics(self) -> dict:
        with open(os.path.join(self.model_dir, "metrics.json")) as f:
            return json.load(f)

    def get_feature_columns(self) -> list:
        metrics = self.get_metrics()
        return metrics["feature_columns"]

    def is_ready(self) -> bool:
        model, baselines, metadata = load_artifacts(self.model_dir)
        return model is not None and baselines is not None and bool(metadata)


ml_service = MLService()
