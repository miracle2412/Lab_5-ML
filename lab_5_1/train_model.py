
"""
Laboratory Work No. 5.1
Customer Visit Prediction — Model Training

This module trains, evaluates, and serializes
a machine learning pipeline for deployment
as an asynchronous REST API.
"""

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    brier_score_loss
)


# ==================================================
# 1. Configuration
# ==================================================

SEED = 42

BASE_DIR = Path(__file__).resolve().parent

DATA_PATH = (
    BASE_DIR / "data" / "hillstrom_email_marketing.csv"
)

MODEL_PATH = BASE_DIR / "models" / "model.joblib"

METRICS_PATH = BASE_DIR / "results" / "metrics.json"

MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)

NUMERICAL_FEATURES = [
    "recency",
    "history"
]

BINARY_FEATURES = [
    "mens",
    "womens",
    "newbie"
]

CATEGORICAL_FEATURES = [
    "zip_code",
    "channel"
]

FEATURES = (
    NUMERICAL_FEATURES
    + BINARY_FEATURES
    + CATEGORICAL_FEATURES
)

TARGET = "visit"


# ==================================================
# 2. Data Loading
# ==================================================

def load_dataset():

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}"
        )

    df = pd.read_csv(DATA_PATH)

    required_columns = FEATURES + [TARGET]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    if df[required_columns].isna().any().any():
        raise ValueError(
            "Missing values detected in selected columns."
        )

    X = df[FEATURES].copy()
    y = df[TARGET].astype(int)

    print(f"Dataset size: {len(df):,}")
    print(f"Input features: {len(FEATURES)}")
    print(f"Positive outcome rate: {y.mean():.2%}")

    return X, y


# ==================================================
# 3. Machine Learning Pipeline
# ==================================================

def create_pipeline():

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "numerical",
                StandardScaler(),
                NUMERICAL_FEATURES
            ),
            (
                "binary",
                "passthrough",
                BINARY_FEATURES
            ),
            (
                "categorical",
                OneHotEncoder(
                    handle_unknown="ignore"
                ),
                CATEGORICAL_FEATURES
            )
        ]
    )

    classifier = LogisticRegression(
        C=1.0,
        max_iter=2000,
        random_state=SEED
    )

    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", classifier)
    ])

    return pipeline


# ==================================================
# 4. Model Evaluation
# ==================================================

def evaluate_model(model, X_test, y_test):

    probabilities = model.predict_proba(X_test)[:, 1]

    predictions = (
        probabilities >= 0.5
    ).astype(int)

    metrics = {
        "accuracy": float(
            accuracy_score(y_test, predictions)
        ),
        "precision": float(
            precision_score(
                y_test,
                predictions,
                zero_division=0
            )
        ),
        "recall": float(
            recall_score(
                y_test,
                predictions,
                zero_division=0
            )
        ),
        "f1_score": float(
            f1_score(
                y_test,
                predictions,
                zero_division=0
            )
        ),
        "roc_auc": float(
            roc_auc_score(y_test, probabilities)
        ),
        "average_precision": float(
            average_precision_score(
                y_test,
                probabilities
            )
        ),
        "brier_score": float(
            brier_score_loss(
                y_test,
                probabilities
            )
        )
    }

    return metrics


# ==================================================
# 5. Training and Serialization
# ==================================================

def main():

    print("=" * 65)
    print("CUSTOMER VISIT PREDICTION")
    print("Laboratory Work No. 5.1")
    print("=" * 65)

    X, y = load_dataset()

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=SEED,
        stratify=y
    )

    print("\nDATASET PARTITION")
    print("-" * 65)
    print(f"Training records: {len(X_train):,}")
    print(f"Test records:     {len(X_test):,}")

    model = create_pipeline()

    print("\nTRAINING MODEL")
    print("-" * 65)

    start_time = time.perf_counter()

    model.fit(X_train, y_train)

    training_time = time.perf_counter() - start_time

    print(f"Training time: {training_time:.4f} seconds")

    metrics = evaluate_model(
        model,
        X_test,
        y_test
    )

    print("\nMODEL EVALUATION")
    print("-" * 65)

    for name, value in metrics.items():

        print(f"{name:25s}: {value:.4f}")

    # Serialize the complete preprocessing pipeline
    joblib.dump(model, MODEL_PATH)

    metadata = {
        "model_name": "Logistic Regression",
        "model_version": "1.0.0",
        "dataset": "Hillstrom Email Marketing",
        "dataset_size": int(len(X)),
        "training_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "random_seed": SEED,
        "classification_threshold": 0.5,
        "features": FEATURES,
        "target": TARGET,
        "training_time_seconds": training_time,
        "metrics": metrics
    }

    with open(METRICS_PATH, "w") as file:

        json.dump(
            metadata,
            file,
            indent=4
        )

    print("\nSAVED ARTIFACTS")
    print("-" * 65)

    print(f"Model:   {MODEL_PATH}")
    print(f"Metrics: {METRICS_PATH}")

    # Verify model serialization
    restored_model = joblib.load(MODEL_PATH)

    sample = X_test.iloc[[0]]

    original_prediction = model.predict_proba(sample)
    restored_prediction = restored_model.predict_proba(sample)

    assert np.allclose(
        original_prediction,
        restored_prediction
    )

    print("\nSERIALIZATION CHECK: PASSED")

    print("\nSAMPLE PREDICTION")
    print("-" * 65)

    print(sample.to_string(index=False))

    probability = restored_prediction[0, 1]

    print(f"\nVisit probability: {probability:.4%}")

    print("=" * 65)
    print("MODEL TRAINING SUCCESSFULLY COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    main()
