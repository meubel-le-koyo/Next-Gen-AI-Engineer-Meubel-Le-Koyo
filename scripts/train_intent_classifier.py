
#!/usr/bin/env python3
"""
Train Intent Classifier — 2 models comparison
Logistic Regression vs SVM with TF-IDF features.
Evaluate on test set and custom informal/typo queries.
"""

import sys
import json
import joblib
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    accuracy_score
)

# Add app to path
sys.path.insert(0, str(Path(__file__).parent.parent))

DATA_DIR = Path(__file__).parent.parent / "data" / "raw"
<<<<<<< HEAD
MODELS_DIR = Path(__file__).parent.parent / "models" / "audit"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
=======
MODELS_DIR = Path(__file__).parent.parent / "models"
REPORTS_DIR = Path(__file__).parent.parent / "reports"
MODELS_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)
>>>>>>> origin/stagging

INTENT_CLASSES = [
    "tanya_produk",
    "sistem_tabung",
    "custom_order",
    "out_of_scope"
]


def load_data():
<<<<<<< HEAD
    """Load and validate train and test datasets."""

    train_df = pd.read_csv(DATA_DIR / "intent_train.csv")
    test_df = pd.read_csv(DATA_DIR / "intent_test.csv")

    required_columns = {"text", "intent"}

    for name, df in [
        ("intent_train.csv", train_df),
        ("intent_test.csv", test_df)
    ]:
        missing = required_columns - set(df.columns)

        if missing:
            raise ValueError(f"{name} missing columns: {missing}")

    overlap = set(train_df["text"]) & set(test_df["text"])

    if overlap:
        raise ValueError(
            f"Data leakage detected: {len(overlap)} overlapping texts"
        )

    print(f"Dataset loaded: {len(train_df)} train, {len(test_df)} test")

    print(
        "Class distribution (train):",
        train_df["intent"].value_counts().to_dict()
    )

    print(
        "Class distribution (test):",
        test_df["intent"].value_counts().to_dict()
    )

    return (
        train_df["text"].values,
        train_df["intent"].values,
        test_df["text"].values,
        test_df["intent"].values
    )
=======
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
>>>>>>> origin/stagging


def train_and_eval(
    model_type,
    X_train,
    y_train,
    X_test,
    y_test,
    vectorizer
):
    """Train and evaluate one classifier."""

    print(f"\n{'=' * 60}")
    print(f"Training {model_type}...")
    print("=" * 60)

    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    if model_type == "Logistic Regression":
        model = LogisticRegression(
            max_iter=200,
            random_state=42,
            class_weight="balanced"
        )

    elif model_type.startswith("SVM"):
        model = LinearSVC(
            max_iter=5000,
            random_state=42,
            class_weight="balanced",
            dual="auto"
        )

    else:
        raise ValueError(f"Unknown model type: {model_type}")

    model.fit(X_train_vec, y_train)

    y_pred = model.predict(X_test_vec)

    acc = accuracy_score(y_test, y_pred)
    f1_macro = f1_score(
        y_test, y_pred, average="macro", zero_division=0
    )
    f1_weighted = f1_score(
        y_test, y_pred, average="weighted", zero_division=0
    )

    print(
        f"\nAccuracy: {acc:.4f} "
        f"({int((y_pred == y_test).sum())}/{len(y_test)} correct)"
    )

    print(f"F1-Score (macro): {f1_macro:.4f}")
    print(f"F1-Score (weighted): {f1_weighted:.4f}")

    print("\nClassification Report:")

    print(
        classification_report(
            y_test,
            y_pred,
            labels=INTENT_CLASSES,
            target_names=INTENT_CLASSES,
            zero_division=0
        )
    )

    cm = confusion_matrix(
        y_test,
        y_pred,
        labels=INTENT_CLASSES
    )

    print("\nConfusion Matrix:")
    print(cm)
    print("Rows=True label, Cols=Predicted label")

    precision_per_class = precision_score(
        y_test,
        y_pred,
        average=None,
        labels=INTENT_CLASSES,
        zero_division=0
    )

    recall_per_class = recall_score(
        y_test,
        y_pred,
        average=None,
        labels=INTENT_CLASSES,
        zero_division=0
    )

    f1_per_class = f1_score(
        y_test,
        y_pred,
        average=None,
        labels=INTENT_CLASSES,
        zero_division=0
    )

    results = {
        "model": model_type,
        "accuracy": float(acc),
        "f1_macro": float(f1_macro),
        "f1_weighted": float(f1_weighted),
        "per_class": {
            cls: {
                "precision": float(p),
                "recall": float(r),
                "f1": float(f1),
                "support": int((y_test == cls).sum())
            }
            for cls, p, r, f1 in zip(
                INTENT_CLASSES,
                precision_per_class,
                recall_per_class,
                f1_per_class
            )
        },
        "confusion_matrix": cm.tolist()
    }

    return model, vectorizer, results


def run_custom_tests(test_name, tests, model, vectorizer):
    """Run additional tests outside the fixed test dataset."""

    print("\n" + "=" * 60)
    print(test_name)
    print("=" * 60)

    results = []

    for text, expected in tests:
        X_input = vectorizer.transform([text])
        predicted = model.predict(X_input)[0]

        status = "OK" if predicted == expected else "ERROR"

        result = {
            "text": text,
            "expected": expected,
            "predicted": str(predicted),
            "status": status
        }

        results.append(result)

        print(f"Query    : {text}")
        print(f"Expected : {expected}")
        print(f"Predicted: {predicted}")
        print(f"Status   : {status}")
        print("-" * 40)

    correct = sum(
        result["status"] == "OK"
        for result in results
    )

    print(f"Hasil: {correct}/{len(results)} benar")

    return results


def main():

    print("Intent Classifier Training & Evaluation")
    print("=" * 60)

    X_train, y_train, X_test, y_test = load_data()

    results_all = []

    # Model 1: Logistic Regression
    vec_lr = TfidfVectorizer(
        max_features=500,
        ngram_range=(1, 2),
        lowercase=True
    )

    model_lr, vec_lr, results_lr = train_and_eval(
        "Logistic Regression",
        X_train,
        y_train,
        X_test,
        y_test,
        vec_lr
    )

    results_all.append(results_lr)

    # Model 2: Character n-gram SVM
    vec_svm = TfidfVectorizer(
        analyzer="char",
        ngram_range=(2, 5),
        sublinear_tf=True,
        lowercase=True
    )

    model_svm, vec_svm, results_svm = train_and_eval(
        "SVM (LinearSVC, char 2-5 n-grams)",
        X_train,
        y_train,
        X_test,
        y_test,
        vec_svm
    )

    results_all.append(results_svm)

    # Informal Indonesian tests
    informal_tests = [
        ("nomor wa pak nanang", "tanya_produk"),
        ("mau tanya harga", "tanya_produk"),
        ("bisa nyicil nggak", "sistem_tabung"),
        ("bikin lemari sesuai ukuran", "custom_order"),
        ("meja sultan 5 meter harganya brp?", "tanya_produk"),
    ]

    # Typo and abbreviation tests
    typo_tests = [
        ("brp hrga lemari jati", "tanya_produk"),
        ("no wa pak nanang brp", "tanya_produk"),
        ("bsa nyicil ga", "sistem_tabung"),
        ("bkin lemari sesuai ukurn", "custom_order"),
        ("lemari jati msh ad ga", "tanya_produk"),
        ("dp plg rendah brp", "sistem_tabung"),
        ("bsa bkin meja ukuran sndri", "custom_order"),
    ]

    informal_results = run_custom_tests(
        "INFORMAL INDONESIAN TEST",
        informal_tests,
        model_svm,
        vec_svm
    )

    typo_results = run_custom_tests(
        "TYPO & ABBREVIATION TEST",
        typo_tests,
        model_svm,
        vec_svm
    )

        # Jambi language tests
    jambi_tests = [
        ("hargo meja makan brp ya", "tanya_produk"),
        ("nak tanyo hargo lemari jati", "tanya_produk"),
        ("biso nyicil dak?", "sistem_tabung"),
        ("dak biso bayar lunas, biso nyicil?", "sistem_tabung"),
        ("nak buat lemari sesuai ukuran kamar", "custom_order"),
        ("biso buat meja sesuai ukuran dewek?", "custom_order"),
        ("nomor wa pak nanang berapo?", "tanya_produk"),
        ("lemari jati ado dak?", "tanya_produk"),
    ]

    jambi_results = run_custom_tests(
        "JAMBI LANGUAGE TEST",
        jambi_tests,
        model_svm,
        vec_svm
    )

    # Compare models
    print("\n" + "=" * 60)
    print("MODEL COMPARISON")
    print("=" * 60)

    comparison = pd.DataFrame([
        {
            "Model": result["model"],
            "Accuracy": f"{result['accuracy']:.4f}",
            "F1-Macro": f"{result['f1_macro']:.4f}",
            "F1-Weighted": f"{result['f1_weighted']:.4f}"
        }
        for result in results_all
    ])

    print(comparison.to_string(index=False))

    # Select best model based on F1-weighted
    best_idx = int(
        np.argmax([
            result["f1_weighted"]
            for result in results_all
        ])
    )

    best_vectorizer = vec_lr if best_idx == 0 else vec_svm
    best_model = model_lr if best_idx == 0 else model_svm

    test_predictions = best_model.predict(
        best_vectorizer.transform(X_test)
    )

    errors = [
        {
            "text": str(text),
            "expected": str(expected),
            "predicted": str(predicted)
        }
        for text, expected, predicted in zip(
            X_test,
            y_test,
            test_predictions
        )
        if expected != predicted
    ]

    results_all[best_idx]["error_analysis"] = errors
    results_all[best_idx]["error_count"] = len(errors)

    best_model_name = results_all[best_idx]["model"]

    print(
        f"\nBEST MODEL: {best_model_name} "
        f"(F1-Weighted: {results_all[best_idx]['f1_weighted']:.4f})"
    )

    # Save best model and vectorizer
    if best_idx == 0:
        joblib.dump(
            vec_lr,
            MODELS_DIR / "tfidf_vectorizer_logistic_regression.pkl"
        )

        joblib.dump(
            model_lr,
            MODELS_DIR / "intent_model_logistic_regression.pkl"
        )

        print("Saved Logistic Regression model.")

    else:
        joblib.dump(
            vec_svm,
            MODELS_DIR / "tfidf_vectorizer_svm.pkl"
        )

        joblib.dump(
            model_svm,
            MODELS_DIR / "intent_model_svm.pkl"
        )

        print("Saved SVM model.")

    # Save evaluation report
    eval_report = {
        "timestamp": pd.Timestamp.now().isoformat(),
        "best_model": best_model_name,
        "models": results_all,
        "custom_tests": {
            "informal_indonesian": informal_results,
            "typo_abbreviation": typo_results,
            "jambi_language": jambi_results
        },
        "recommendation": (
            f"Use {best_model_name} for production. "
            f"F1-weighted: {results_all[best_idx]['f1_weighted']:.4f}"
        )
    }

<<<<<<< HEAD
    report_path = MODELS_DIR / "evaluation_report.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(
            eval_report,
            file,
            indent=2,
            ensure_ascii=False
        )

    print(f"Saved evaluation report: {report_path}")

    print("\n" + "=" * 60)
=======
    report_path = REPORTS_DIR / "evaluation_report.json"
    with open(report_path, 'w') as f:
        json.dump(eval_report, f, indent=2)

    print(f"✓ Saved evaluation report: {report_path}")
    print("\n" + "="*60)
>>>>>>> origin/stagging
    print("Training complete!")


if __name__ == "__main__":
    main()
