#!/usr/bin/env python3
"""
Train Intent Classifier — 2 models comparison
Logistic Regression vs SVM with TF-IDF features
Evaluate on test set (32 samples from dataset_intent_classification.csv)
"""

import sys
import pandas as pd
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.metrics import (
    classification_report, confusion_matrix, f1_score, precision_score, recall_score, accuracy_score
)
import json
import joblib
import numpy as np

# Add app to path
sys.path.insert(0, str(Path(__file__).parent.parent))

DATA_DIR = Path(__file__).parent.parent / "data" / "raw"
MODELS_DIR = Path(__file__).parent.parent / "models"
REPORTS_DIR = Path(__file__).parent.parent / "reports"
MODELS_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)

INTENT_CLASSES = ["tanya_produk", "sistem_tabung", "custom_order", "out_of_scope"]


def load_data():
    """Load official intent classification dataset (DS upstream split)."""
    train_df = pd.read_csv(DATA_DIR / "intent_train.csv")
    test_df = pd.read_csv(DATA_DIR / "intent_test.csv")

    print(f"Dataset loaded from official DS split: {len(train_df)} train, {len(test_df)} test")
    print(f"Class distribution (train): {train_df['intent'].value_counts().to_dict()}")
    print(f"Class distribution (test): {test_df['intent'].value_counts().to_dict()}")

    # Verify leakage
    train_texts = set(train_df['text'].str.lower().str.strip())
    test_texts = set(test_df['text'].str.lower().str.strip())
    overlap = train_texts & test_texts
    if overlap:
        raise ValueError(f"Data leakage detected: {len(overlap)} texts in both train and test!")

    return (train_df['text'].values, train_df['intent'].values,
            test_df['text'].values, test_df['intent'].values)


def train_and_eval(model_type, X_train, y_train, X_test, y_test, vectorizer):
    """Train model and evaluate."""
    print(f"\n{'='*60}")
    print(f"Training {model_type}...")
    print('='*60)

    # Vectorize
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    # Train
    if model_type == "Logistic Regression":
        model = LogisticRegression(max_iter=200, random_state=42, class_weight='balanced')
    elif model_type.startswith("SVM (LinearSVC"):
        model = LinearSVC(max_iter=5000, random_state=42, class_weight='balanced', dual="auto")
    else:
        raise ValueError(f"Unknown model type: {model_type}")

    model.fit(X_train_vec, y_train)

    # Predict
    y_pred = model.predict(X_test_vec)

    # Evaluate
    acc = accuracy_score(y_test, y_pred)
    f1_macro = f1_score(y_test, y_pred, average='macro')
    f1_weighted = f1_score(y_test, y_pred, average='weighted')

    print(f"\nAccuracy: {acc:.4f} ({int(acc * len(y_test))}/{len(y_test)} correct)")
    print(f"F1-Score (macro): {f1_macro:.4f}")
    print(f"F1-Score (weighted): {f1_weighted:.4f}")

    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=INTENT_CLASSES))

    print("\nConfusion Matrix:")
    cm = confusion_matrix(y_test, y_pred, labels=INTENT_CLASSES)
    print(cm)
    print(f"Rows=True label, Cols=Predicted label")

    # Per-class metrics
    precision_per_class = precision_score(y_test, y_pred, average=None, labels=INTENT_CLASSES)
    recall_per_class = recall_score(y_test, y_pred, average=None, labels=INTENT_CLASSES)
    f1_per_class = f1_score(y_test, y_pred, average=None, labels=INTENT_CLASSES)

    results = {
        'model': model_type,
        'accuracy': float(acc),
        'f1_macro': float(f1_macro),
        'f1_weighted': float(f1_weighted),
        'per_class': {
            cls: {
                'precision': float(p),
                'recall': float(r),
                'f1': float(f1),
                'support': int((y_test == cls).sum())
            }
            for cls, p, r, f1 in zip(INTENT_CLASSES, precision_per_class, recall_per_class, f1_per_class)
        },
        'confusion_matrix': cm.tolist()
    }

    return model, vectorizer, results


def main():
    print("Intent Classifier Training & Evaluation")
    print("=" * 60)

    X_train, y_train, X_test, y_test = load_data()

    # Train 2 models
    results_all = []

    # Model 1: Logistic Regression
    vec_lr = TfidfVectorizer(max_features=500, ngram_range=(1, 2), lowercase=True)
    model_lr, vec_lr, results_lr = train_and_eval(
        "Logistic Regression", X_train, y_train, X_test, y_test, vec_lr
    )
    results_all.append(results_lr)

    # Model 2: Character n-gram SVM; handles Indonesian word variants and typos better.
    vec_svm = TfidfVectorizer(
        analyzer="char", ngram_range=(2, 5), sublinear_tf=True, lowercase=True
    )
    model_svm, vec_svm, results_svm = train_and_eval(
        "SVM (LinearSVC, char 2-5 n-grams)", X_train, y_train, X_test, y_test, vec_svm
    )
    results_all.append(results_svm)

    # Compare and select best
    print(f"\n{'='*60}")
    print("MODEL COMPARISON")
    print('='*60)
    comparison = pd.DataFrame([
        {
            'Model': r['model'],
            'Accuracy': f"{r['accuracy']:.4f}",
            'F1-Macro': f"{r['f1_macro']:.4f}",
            'F1-Weighted': f"{r['f1_weighted']:.4f}"
        }
        for r in results_all
    ])
    print(comparison.to_string(index=False))

    best_idx = np.argmax([r['f1_weighted'] for r in results_all])
    # Keep full test predictions for reproducible error analysis.
    best_vectorizer = vec_lr if best_idx == 0 else vec_svm
    best_model = model_lr if best_idx == 0 else model_svm
    test_predictions = best_model.predict(best_vectorizer.transform(X_test))
    errors = [
        {
            'text': text,
            'expected': expected,
            'predicted': predicted,
        }
        for text, expected, predicted in zip(X_test, y_test, test_predictions)
        if expected != predicted
    ]
    results_all[best_idx]['error_analysis'] = errors
    results_all[best_idx]['error_count'] = len(errors)
    best_model_name = results_all[best_idx]['model']
    print(f"\n✅ BEST MODEL: {best_model_name} (F1-Weighted: {results_all[best_idx]['f1_weighted']:.4f})")

    # Save best model
    if best_idx == 0:
        joblib.dump(vec_lr, MODELS_DIR / "tfidf_vectorizer_logistic_regression.pkl")
        joblib.dump(model_lr, MODELS_DIR / "intent_model_logistic_regression.pkl")
        print(f"✓ Saved: {MODELS_DIR}/intent_model_logistic_regression.pkl")
    else:
        joblib.dump(vec_svm, MODELS_DIR / "tfidf_vectorizer_svm.pkl")
        joblib.dump(model_svm, MODELS_DIR / "intent_model_svm.pkl")
        print(f"✓ Saved: {MODELS_DIR}/intent_model_svm.pkl")

    # Save evaluation results
    eval_report = {
        'timestamp': pd.Timestamp.now().isoformat(),
        'best_model': best_model_name,
        'models': results_all,
        'recommendation': f"Use {best_model_name} for production. F1-weighted: {results_all[best_idx]['f1_weighted']:.4f}"
    }

    report_path = REPORTS_DIR / "evaluation_report.json"
    with open(report_path, 'w') as f:
        json.dump(eval_report, f, indent=2)

    print(f"✓ Saved evaluation report: {report_path}")
    print("\n" + "="*60)
    print("Training complete!")


if __name__ == '__main__':
    main()
