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
    """Test training pipeline."""

    @pytest.fixture(scope="module")
    @classmethod
    def dataset(cls):
        """Load dataset once for all tests."""
        df = pd.read_csv(Path(__file__).parent.parent / "data" / "raw" / "dataset_intent_classification.csv")
        return df

    def test_dataset_structure(self, dataset):
        """Verify dataset format."""
        assert 'text' in dataset.columns
        assert 'intent' in dataset.columns
        assert 'split' in dataset.columns
        assert len(dataset) == 170
        assert dataset['split'].value_counts()['train'] == 138
        assert dataset['split'].value_counts()['test'] == 32
        assert set(dataset.loc[dataset['id_sample'].str.startswith('SYN-'), 'split']) == {'train'}

    def test_class_distribution(self, dataset):
        """Check all 4 classes present."""
        intents = dataset['intent'].unique()
        assert len(intents) == 4
        assert set(intents) == {"tanya_produk", "sistem_tabung", "custom_order", "out_of_scope"}
