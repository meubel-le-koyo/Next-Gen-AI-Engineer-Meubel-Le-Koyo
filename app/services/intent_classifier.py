"""
Intent Classifier Service — ML-based classifier for 4 intent classes.
Trained on dataset_intent_classification.csv with Logistic Regression and SVM.
Fallback to rule-based guardrail if needed.
"""

import joblib
from pathlib import Path
from typing import Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
import numpy as np


class IntentClassifier:
    """
    ML-based intent classifier with two model options:
    - Model A: Logistic Regression (fast, interpretable)
    - Model B: SVM (higher precision, slightly slower)
    """

    INTENT_CLASSES = ["tanya_produk", "sistem_tabung", "custom_order", "out_of_scope"]
    MODEL_DIR = Path(__file__).parent.parent.parent / "models"

    def __init__(self, model_type="logistic_regression"):
        """
        Args:
            model_type: "logistic_regression" or "svm"
        """
        self.model_type = model_type
        self.vectorizer = None
        self.model = None
        self._load_or_init()

    def _load_or_init(self):
        """Load pre-trained model or init new one."""
        self.MODEL_DIR.mkdir(exist_ok=True)
        vec_path = self.MODEL_DIR / f"tfidf_vectorizer_{self.model_type}.pkl"
        model_path = self.MODEL_DIR / f"intent_model_{self.model_type}.pkl"

        if vec_path.exists() and model_path.exists():
            self.vectorizer = joblib.load(vec_path)
            self.model = joblib.load(model_path)
        else:
            # Init empty; will be trained later
            self.vectorizer = TfidfVectorizer(max_features=500, ngram_range=(1, 2), lowercase=True)
            if self.model_type == "logistic_regression":
                self.model = LogisticRegression(max_iter=200, random_state=42, class_weight='balanced')
            elif self.model_type == "svm":
                self.model = LinearSVC(max_iter=2000, random_state=42, class_weight='balanced', dual=False)

    def train(self, texts, labels):
        """Train classifier on texts and labels."""
        X = self.vectorizer.fit_transform(texts)
        self.model.fit(X, labels)
        self._save_models()

    def _save_models(self):
        """Save trained models to disk."""
        self.MODEL_DIR.mkdir(exist_ok=True)
        joblib.dump(self.vectorizer, self.MODEL_DIR / f"tfidf_vectorizer_{self.model_type}.pkl")
        joblib.dump(self.model, self.MODEL_DIR / f"intent_model_{self.model_type}.pkl")

    def predict(self, text: str) -> Tuple[str, float]:
        """
        Predict intent for a single text.
        Returns: (intent_label, confidence_score)
        """
        if self.model is None or self.vectorizer is None:
            raise RuntimeError(f"Model {self.model_type} not trained. Call train() first.")

        X = self.vectorizer.transform([text])
        intent_label = str(self.model.predict(X)[0])

        # Get confidence (distance from decision boundary or probability)
        if hasattr(self.model, 'predict_proba'):
            proba = self.model.predict_proba(X)[0]
            confidence = float(np.max(proba))
        elif hasattr(self.model, 'decision_function'):
            decision = self.model.decision_function(X)[0]
            # Normalize to [0, 1] using sigmoid
            confidence = float(1 / (1 + np.exp(-np.max(decision))))
        else:
            confidence = 0.5

        return intent_label, confidence

    def predict_batch(self, texts):
        """Predict intents for multiple texts."""
        return [self.predict(t) for t in texts]


# Singleton instances
lr_classifier = IntentClassifier(model_type="logistic_regression")
svm_classifier = IntentClassifier(model_type="svm")
