
import json
from pathlib import Path
from collections import Counter
from time import perf_counter

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score
)

from verivox.classifier import (
    MLClassifier,
    load_dataset,
    LABELS
)


ROOT = Path(__file__).resolve().parents[1]

TRAIN_PATH = ROOT / "data" / "training_data.csv"

EVAL_PATH = ROOT / "data" / "evaluation_data.csv"

MODEL_PATH = ROOT / "data" / "verivox_model.joblib"

REPORT_PATH = ROOT / "benchmarks" / "ml_metrics.json"


def main():

    print("\nVERIVOX ML TRAINING")
    print("=" * 50)

    x_train, y_train = load_dataset(TRAIN_PATH)

    x_test, y_test = load_dataset(EVAL_PATH)

    print("Training samples:", len(x_train))
    print("Evaluation samples:", len(x_test))

    print("\nTraining distribution:")
    print(dict(Counter(y_train)))

    print("\nEvaluation distribution:")
    print(dict(Counter(y_test)))

    train_texts = {
        text.strip().casefold()
        for text in x_train
    }

    test_texts = {
        text.strip().casefold()
        for text in x_test
    }

    if train_texts & test_texts:
        raise ValueError(
            "Training and evaluation data overlap"
        )

    classifier = MLClassifier()

    start = perf_counter()

    classifier.train(x_train, y_train)

    training_time = perf_counter() - start

    predictions = classifier.predict_batch(x_test)

    metrics = {

        "training_samples": len(x_train),

        "evaluation_samples": len(x_test),

        "dataset_type": "synthetic",

        "accuracy": float(
            accuracy_score(y_test, predictions)
        ),

        "precision_macro": float(
            precision_score(
                y_test,
                predictions,
                average="macro",
                zero_division=0
            )
        ),

        "recall_macro": float(
            recall_score(
                y_test,
                predictions,
                average="macro",
                zero_division=0
            )
        ),

        "f1_macro": float(
            f1_score(
                y_test,
                predictions,
                average="macro",
                zero_division=0
            )
        ),

        "training_time_seconds": training_time,

        "labels": list(LABELS),

        "confusion_matrix": confusion_matrix(
            y_test,
            predictions,
            labels=LABELS
        ).tolist(),

        "classification_report": classification_report(
            y_test,
            predictions,
            labels=LABELS,
            output_dict=True,
            zero_division=0
        )

    }

    print("\nMODEL EVALUATION")
    print("=" * 50)

    print(f"Accuracy: {metrics['accuracy']:.2%}")

    print(
        f"Precision: "
        f"{metrics['precision_macro']:.2%}"
    )

    print(
        f"Recall: "
        f"{metrics['recall_macro']:.2%}"
    )

    print(
        f"F1-score: "
        f"{metrics['f1_macro']:.2%}"
    )

    print(
        f"Training time: "
        f"{training_time:.4f} seconds"
    )

    print("\nCLASSIFICATION REPORT")

    print(
        classification_report(
            y_test,
            predictions,
            labels=LABELS,
            zero_division=0
        )
    )

    print("\nCONFUSION MATRIX")
    print(list(LABELS))

    print(
        confusion_matrix(
            y_test,
            predictions,
            labels=LABELS
        )
    )

    print("\nINCORRECT PREDICTIONS")

    for text, actual, predicted in zip(
        x_test,
        y_test,
        predictions
    ):

        if actual != predicted:

            print("\nText:", text)
            print("Expected:", actual)
            print("Predicted:", predicted)

    classifier.save(MODEL_PATH)

    REPORT_PATH.write_text(
        json.dumps(metrics, indent=4),
        encoding="utf-8"
    )

    print("\nModel saved:", MODEL_PATH)

    print("Metrics saved:", REPORT_PATH)

    print("\nTRAINING COMPLETED")


if __name__ == "__main__":
    main()
