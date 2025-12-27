
from pathlib import Path
import json
import yaml
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

def run_training(config_path: str = "ml/configs/config.yaml") -> dict:
    with open(config_path, "r") as f:
        cfg = yaml.safe_load(f)
    seed = cfg.get("seed", 42)

    data = pd.read_csv(cfg["paths"]["train_csv"])
    X = data.drop(columns=["target"])
    y = data["target"]

    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=seed, stratify=y
    )

    model = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=500))])
    model.fit(X_train, y_train)

    preds = model.predict(X_val)
    acc = accuracy_score(y_val, preds)
    f1 = f1_score(y_val, preds)

    out_dir = Path(cfg["paths"]["model_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out_dir / "baseline_model.joblib")
    metrics = {"accuracy": round(acc, 4), "f1": round(f1, 4)}
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics
