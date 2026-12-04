
import csv
from pathlib import Path

import joblib

from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


LABELS = (
    "safe",
    "credential_request",
    "threat",
    "abuse",
    "prompt_injection",
    "legal_claim"
)


def load_dataset(path):

    texts = []
    labels = []

    with open(
        path,
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        if reader.fieldnames != ["text", "label"]:
            raise ValueError("Invalid dataset header")

        for row in reader:

            text = row["text"].strip()
            label = row["label"].strip()

            if not text:
                raise ValueError("Empty training text")

            if label not in LABELS:
                raise ValueError(
                    f"Unknown label: {label}"
                )

            texts.append(text)
            labels.append(label)

    if not texts:
        raise ValueError("Dataset is empty")

    return texts, labels


class MLClassifier:

    def __init__(self):

        self.model = Pipeline([

            (
                "features",
                FeatureUnion([

                    (
                        "word_features",
                        TfidfVectorizer(
                            ngram_range=(1, 2),
                            sublinear_tf=True
                        )
                    ),

                    (
                        "character_features",
                        TfidfVectorizer(
                            analyzer="char_wb",
                            ngram_range=(3, 5),
                            sublinear_tf=True
                        )
                    )

                ])
            ),

            (
                "classifier",
                LogisticRegression(
                    max_iter=1000,
                    class_weight="balanced",
                    random_state=42,
                    C=5.0
                )
            )

        ])

    def train(self, texts, labels):

        self.model.fit(texts, labels)

        return self

    def predict(self, text):

        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        probabilities = self.model.predict_proba(
            [text]
        )[0]

        classes = self.model.classes_

        index = probabilities.argmax()

        return {
            "label": str(classes[index]),
            "confidence": float(probabilities[index]),
            "probabilities": {
                str(label): float(probability)
                for label, probability in zip(
                    classes,
                    probabilities
                )
            }
        }

    def predict_batch(self, texts):

        return self.model.predict(texts)

    def save(self, path):

        path = Path(path)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        joblib.dump(self.model, path)

    @classmethod
    def load(cls, path):

        instance = cls()

        instance.model = joblib.load(path)

        return instance
