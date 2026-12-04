
"""
Intent Classifier Service — ML-based classifier for 4 intent classes.
Trained on dataset_intent_classification.csv with Logistic Regression and SVM.
Fallback to rule-based guardrail if needed.
"""

import joblib
import numpy as np
from pathlib import Path
from typing import Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC


class IntentClassifier:
    """
    ML-based intent classifier with two model options:
    - Model A: Logistic Regression
    - Model B: SVM
    """

    INTENT_CLASSES = [
        "tanya_produk",
        "sistem_tabung",
        "custom_order",
        "out_of_scope"
    ]

    MODEL_DIR = Path(__file__).parent.parent.parent / "models"

    def __init__(self, model_type="logistic_regression"):
        self.model_type = model_type
        self.vectorizer = None
        self.model = None

        # SVM loads the trained audit model.
        # Logistic Regression uses the main models directory.
        self.model_dir = (
            self.MODEL_DIR / "audit"
            if model_type == "svm"
            else self.MODEL_DIR
        )

        self._load_or_init()

    def _load_or_init(self):
        """Load pre-trained model or initialize a new one."""

        self.model_dir.mkdir(parents=True, exist_ok=True)

        vec_path = self.model_dir / f"tfidf_vectorizer_{self.model_type}.pkl"
        model_path = self.model_dir / f"intent_model_{self.model_type}.pkl"

        if vec_path.exists() and model_path.exists():
            self.vectorizer = joblib.load(vec_path)
            self.model = joblib.load(model_path)
            print(f"Loaded {self.model_type} model from {self.model_dir}")

        else:
            if self.model_type == "svm":
                self.vectorizer = TfidfVectorizer(
                    analyzer="char",
                    ngram_range=(2, 5),
                    sublinear_tf=True,
                    lowercase=True
                )

                self.model = LinearSVC(
                    max_iter=5000,
                    random_state=42,
                    class_weight="balanced",
                    dual="auto"
                )

            elif self.model_type == "logistic_regression":
                self.vectorizer = TfidfVectorizer(
                    max_features=500,
                    ngram_range=(1, 2),
                    lowercase=True
                )

                self.model = LogisticRegression(
                    max_iter=200,
                    random_state=42,
                    class_weight="balanced"
                )

            else:
                raise ValueError(f"Unknown model type: {self.model_type}")

    def train(self, texts, labels):
        """Train classifier on texts and labels."""

        X = self.vectorizer.fit_transform(texts)
        self.model.fit(X, labels)
        self._save_models()

    def _save_models(self):
        """Save trained models to disk."""

        self.model_dir.mkdir(parents=True, exist_ok=True)

        joblib.dump(
            self.vectorizer,
            self.model_dir / f"tfidf_vectorizer_{self.model_type}.pkl"
        )

        joblib.dump(
            self.model,
            self.model_dir / f"intent_model_{self.model_type}.pkl"
        )

    def predict(self, text: str) -> Tuple[str, float]:
        """
        Predict intent for a single text.
        Returns: (intent_label, confidence_score)
        """

        if self.model is None or self.vectorizer is None:
            raise RuntimeError(
                f"Model {self.model_type} not trained. Call train() first."
            )

        X = self.vectorizer.transform([text])
        intent_label = str(self.model.predict(X)[0])

        if hasattr(self.model, "predict_proba"):
            proba = self.model.predict_proba(X)[0]
            confidence = float(np.max(proba))

        elif hasattr(self.model, "decision_function"):
            decision = self.model.decision_function(X)[0]
            confidence = float(
                1 / (1 + np.exp(-np.max(decision)))
            )

        else:
            confidence = 0.5

        return intent_label, confidence

    def predict_batch(self, texts):
        """Predict intents for multiple texts."""
        return [self.predict(text) for text in texts]


# Singleton instances
lr_classifier = IntentClassifier(model_type="logistic_regression")
svm_classifier = IntentClassifier(model_type="svm")
