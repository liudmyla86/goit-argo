import os
import shutil
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn

from prometheus_client import CollectorRegistry, Gauge, push_to_gateway

from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, log_loss
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

MLFLOW_TRACKING_URI = os.getenv(
    "MLFLOW_TRACKING_URI",
    "http://localhost:5000"
)

PUSHGATEWAY_URL = os.getenv(
    "PUSHGATEWAY_URL",
    "http://localhost:9091"
)

EXPERIMENT_NAME = "iris-logistic-regression"

BEST_MODEL_DIR = Path("best_model")


# ---------------------------------------------------------
# Push metrics to Prometheus PushGateway
# ---------------------------------------------------------

def push_metrics(run_id, accuracy, loss):
    registry = CollectorRegistry()

    accuracy_gauge = Gauge(
        "mlflow_accuracy",
        "Accuracy of MLflow experiment run",
        ["run_id"],
        registry=registry,
    )

    loss_gauge = Gauge(
        "mlflow_loss",
        "Log loss of MLflow experiment run",
        ["run_id"],
        registry=registry,
    )

    accuracy_gauge.labels(run_id=run_id).set(accuracy)
    loss_gauge.labels(run_id=run_id).set(loss)

    push_to_gateway(
        PUSHGATEWAY_URL,
        job="mlflow_experiment",
        grouping_key={"run_id": run_id},
        registry=registry,
    )


# ---------------------------------------------------------
# Main experiment
# ---------------------------------------------------------

def main():
    print(f"MLflow Tracking URI: {MLFLOW_TRACKING_URI}")
    print(f"PushGateway URL: {PUSHGATEWAY_URL}")

    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT_NAME)

    # Load Iris dataset
    iris = load_iris()

    X_train, X_test, y_train, y_test = train_test_split(
        iris.data,
        iris.target,
        test_size=0.2,
        random_state=42,
        stratify=iris.target,
    )

    # Different model configurations
    experiments = [
        {"C": 0.01, "max_iter": 200},
        {"C": 0.1, "max_iter": 200},
        {"C": 1.0, "max_iter": 300},
        {"C": 10.0, "max_iter": 300},
        {"C": 100.0, "max_iter": 500},
    ]

    best_accuracy = -1.0
    best_loss = float("inf")
    best_model = None
    best_run_id = None
    best_params = None

    for index, params in enumerate(experiments, start=1):

        run_name = f"logreg_C_{params['C']}"

        print()
        print("=" * 60)
        print(f"Run {index}/{len(experiments)}")
        print(f"Parameters: {params}")

        with mlflow.start_run(run_name=run_name) as run:

            model = Pipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "classifier",
                        LogisticRegression(
                            C=params["C"],
                            max_iter=params["max_iter"],
                            random_state=42,
                        ),
                    ),
                ]
            )

            # Train
            model.fit(X_train, y_train)

            # Predictions
            predictions = model.predict(X_test)
            probabilities = model.predict_proba(X_test)

            # Metrics
            accuracy = accuracy_score(y_test, predictions)
            loss = log_loss(y_test, probabilities)

            # Log parameters
            mlflow.log_param("C", params["C"])
            mlflow.log_param("max_iter", params["max_iter"])
            mlflow.log_param("model_type", "LogisticRegression")
            mlflow.log_param("dataset", "Iris")

            # Log metrics
            mlflow.log_metric("accuracy", accuracy)
            mlflow.log_metric("loss", loss)

            # Log model artifact
            mlflow.sklearn.log_model(
                sk_model=model,
                artifact_path="model",
            )

            run_id = run.info.run_id

            # Send metrics to PushGateway
            push_metrics(
                run_id=run_id,
                accuracy=accuracy,
                loss=loss,
            )

            print(f"Run ID:   {run_id}")
            print(f"Accuracy: {accuracy:.4f}")
            print(f"Loss:     {loss:.4f}")

            # Select best model:
            # highest accuracy; if equal, lowest loss
            if (
                accuracy > best_accuracy
                or (
                    accuracy == best_accuracy
                    and loss < best_loss
                )
            ):
                best_accuracy = accuracy
                best_loss = loss
                best_model = model
                best_run_id = run_id
                best_params = params.copy()

    # -----------------------------------------------------
    # Save best model locally
    # -----------------------------------------------------

    if BEST_MODEL_DIR.exists():
        shutil.rmtree(BEST_MODEL_DIR)

    BEST_MODEL_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        best_model,
        BEST_MODEL_DIR / "model.joblib",
    )

    with open(
        BEST_MODEL_DIR / "best_model_info.txt",
        "w",
        encoding="utf-8",
    ) as file:
        file.write(f"Best Run ID: {best_run_id}\n")
        file.write(f"Best Accuracy: {best_accuracy:.6f}\n")
        file.write(f"Best Loss: {best_loss:.6f}\n")
        file.write(f"Best Parameters: {best_params}\n")

    print()
    print("=" * 60)
    print("BEST MODEL")
    print("=" * 60)
    print(f"Run ID:     {best_run_id}")
    print(f"Accuracy:   {best_accuracy:.4f}")
    print(f"Loss:       {best_loss:.4f}")
    print(f"Parameters: {best_params}")
    print(f"Saved to:   {BEST_MODEL_DIR.resolve()}")
    print()
    print("All experiments completed successfully.")


if __name__ == "__main__":
    main()