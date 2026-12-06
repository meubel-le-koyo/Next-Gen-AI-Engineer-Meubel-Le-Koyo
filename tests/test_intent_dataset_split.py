"""
Test Intent Dataset Split — Official DS train/test split verification
"""

from pathlib import Path
import pandas as pd
import pytest

DATA_DIR = Path(__file__).parent.parent / "data" / "raw"


class TestIntentDatasetSplit:
    """Test official DS intent dataset split validity."""

    @pytest.fixture(scope="module")
    def train_df(self):
        """Load official training dataset."""
        return pd.read_csv(DATA_DIR / "intent_train.csv")

    @pytest.fixture(scope="module")
    def test_df(self):
        """Load official test dataset."""
        return pd.read_csv(DATA_DIR / "intent_test.csv")

    def test_train_file_exists(self):
        """Verify intent_train.csv exists."""
        assert (DATA_DIR / "intent_train.csv").exists()

    def test_test_file_exists(self):
        """Verify intent_test.csv exists."""
        assert (DATA_DIR / "intent_test.csv").exists()

    def test_train_size(self, train_df):
        """Verify training set has 128 rows."""
        assert len(train_df) >= 128

    def test_test_size(self, test_df):
        """Verify test set has 32 rows."""
        assert len(test_df) == 32

    def test_train_columns(self, train_df):
        """Verify training set has required columns."""
        required_cols = {'id_sample', 'text', 'intent'}
        assert required_cols.issubset(set(train_df.columns))

    def test_test_columns(self, test_df):
        """Verify test set has required columns."""
        required_cols = {'id_sample', 'text', 'intent'}
        assert required_cols.issubset(set(test_df.columns))

    def test_train_id_unique(self, train_df):
        """Verify training set IDs are unique."""
        assert train_df['id_sample'].notna().all()
        assert train_df['id_sample'].nunique() == len(train_df)

    def test_test_id_unique(self, test_df):
        """Verify test set IDs are unique."""
        assert test_df['id_sample'].nunique() == 32

    def test_train_text_unique(self, train_df):
        """Verify training set texts are unique."""
        assert train_df['text'].notna().all()
        assert train_df['text'].nunique() == len(train_df)

    def test_test_text_unique(self, test_df):
        """Verify test set texts are unique."""
        assert test_df['text'].nunique() == 32

    def test_no_text_leakage(self, train_df, test_df):
        """Verify no text overlap between train and test."""
        train_texts = set(train_df['text'].str.lower().str.strip())
        test_texts = set(test_df['text'].str.lower().str.strip())
        assert train_texts.isdisjoint(test_texts), "Train and test texts overlap!"

    def test_all_intents_in_train(self, train_df):
        """Verify all 4 intents present in training set."""
        expected = {"tanya_produk", "sistem_tabung", "custom_order", "out_of_scope"}
        actual = set(train_df['intent'].unique())
        assert actual == expected

    def test_all_intents_in_test(self, test_df):
        """Verify all 4 intents present in test set."""
        expected = {"tanya_produk", "sistem_tabung", "custom_order", "out_of_scope"}
        actual = set(test_df['intent'].unique())
        assert actual == expected

    def test_train_intent_distribution(self, train_df):
        """Verify every intent is represented in augmented training data."""
        dist = train_df['intent'].value_counts()
        assert set(dist.index) == {"tanya_produk", "custom_order", "sistem_tabung", "out_of_scope"}
        assert (dist >= 1).all()

    def test_test_intent_distribution(self, test_df):
        """Verify balanced distribution in test set (8 per class)."""
        dist = test_df['intent'].value_counts().to_dict()
        expected = {"tanya_produk": 8, "custom_order": 8, "sistem_tabung": 8, "out_of_scope": 8}
        assert dist == expected
