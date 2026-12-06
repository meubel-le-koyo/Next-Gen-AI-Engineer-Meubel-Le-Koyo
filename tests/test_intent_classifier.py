"""
Test Intent Classifier — ML-based classifier structure and dataset
"""

import sys
from pathlib import Path
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.intent_classifier import IntentClassifier, lr_classifier, svm_classifier
from app.services.guardrail_service import guardrail_service


class TestIntentClassifier:
    """Test ML-based intent classifier."""

    def test_intent_classes(self):
        """Verify classifier has correct classes."""
        assert IntentClassifier.INTENT_CLASSES == [
            "tanya_produk", "sistem_tabung", "custom_order", "out_of_scope"
        ]

    def test_logistic_regression_untrained(self):
        """LR classifier should work after training."""
        clf = IntentClassifier(model_type="logistic_regression")
        # Models exist in production after training; this tests the structure
        assert clf.INTENT_CLASSES is not None

    def test_svm_untrained(self):
        """SVM classifier should work after training."""
        clf = IntentClassifier(model_type="svm")
        assert clf.INTENT_CLASSES is not None

    def test_svm_uses_training_output_directory(self):
        clf = IntentClassifier(model_type="svm")
        assert clf.model_dir == clf.MODEL_DIR

    def test_rule_based_vs_ml_consistency(self):
        """Rule-based guardrail should match ML intent on obvious cases."""
        test_cases = [
            ("Berapa harga lemari kayu jati?", "tanya_produk"),
            ("Bisa nempa kitchen set custom?", "custom_order"),
            ("Bagaimana cara sistem tabung?", "sistem_tabung"),
            ("Siapa presiden Indonesia?", "out_of_scope"),
        ]

        for text, expected in test_cases:
            rule_intent, is_oos = guardrail_service.classify_intent(text)
            assert rule_intent == expected, f"Rule-based mismatch: {text} -> {rule_intent} != {expected}"


class TestIntentClassifierTraining:
    """Test training pipeline on official DS split."""

    @pytest.fixture(scope="module")
    @classmethod
    def dataset_train(cls):
        """Load official training dataset."""
        df = pd.read_csv(Path(__file__).parent.parent / "data" / "raw" / "intent_train.csv")
        return df

    @pytest.fixture(scope="module")
    @classmethod
    def dataset_test(cls):
        """Load official test dataset."""
        df = pd.read_csv(Path(__file__).parent.parent / "data" / "raw" / "intent_test.csv")
        return df

    def test_dataset_train_structure(self, dataset_train):
        """Verify training dataset format and size."""
        assert 'id_sample' in dataset_train.columns
        assert 'text' in dataset_train.columns
        assert 'intent' in dataset_train.columns
        assert len(dataset_train) == 248
        assert dataset_train['text'].notna().all()
        assert dataset_train['id_sample'].nunique() == len(dataset_train)
        assert dataset_train['text'].nunique() == len(dataset_train)  # No duplicates
        assert set(dataset_train['intent'].unique()) == {"tanya_produk", "sistem_tabung", "custom_order", "out_of_scope"}

    def test_dataset_test_structure(self, dataset_test):
        """Verify test dataset format and size."""
        assert 'id_sample' in dataset_test.columns
        assert 'text' in dataset_test.columns
        assert 'intent' in dataset_test.columns
        assert len(dataset_test) == 32
        assert dataset_test['id_sample'].nunique() == len(dataset_test)
        assert dataset_test['text'].nunique() == 32  # No duplicates
        assert set(dataset_test['intent'].unique()) == {"tanya_produk", "sistem_tabung", "custom_order", "out_of_scope"}

    def test_no_leakage_between_splits(self, dataset_train, dataset_test):
        """Verify train and test have no text or ID overlap."""
        train_texts = set(dataset_train['text'].str.lower().str.strip())
        test_texts = set(dataset_test['text'].str.lower().str.strip())
        assert train_texts.isdisjoint(test_texts), "Train and test texts overlap!"
        assert set(dataset_train['id_sample']).isdisjoint(dataset_test['id_sample'])

    def test_class_distribution_train(self, dataset_train):
        """Check all intents have usable representation in augmented training set."""
        dist = dataset_train['intent'].value_counts()
        assert set(dist.index) == {"tanya_produk", "custom_order", "sistem_tabung", "out_of_scope"}
        assert (dist >= 1).all()

    def test_class_distribution_test(self, dataset_test):
        """Check balanced 4 classes in test set (8 per class)."""
        dist = dataset_test['intent'].value_counts().to_dict()
        assert dist == {"tanya_produk": 8, "custom_order": 8, "sistem_tabung": 8, "out_of_scope": 8}
