from datetime import datetime, timezone
from unittest.mock import MagicMock, Mock, patch

from app.services.product_service import ProductService


def product(product_id, name, category="Lemari", featured=False, status="Tersedia"):
    return {
        "id": product_id,
        "name": name,
        "category": category,
        "price": 1000,
        "image": "main.jpg",
        "images": ["main.jpg"],
        "description": "Kayu jati solid",
        "material": "Kayu Jati Solid",
        "production_time": "2 bulan",
        "stock_status": status,
        "featured": featured,
        "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
    }


def test_recommend_returns_relevant_available_products_and_limit():
    service = ProductService(fetch_rows=lambda query: [
        product(1, "Lemari Jati", featured=True),
        product(2, "Meja Jati", category="Meja"),
        product(3, "Lemari Minimalis"),
        product(4, "Lemari Preorder", status="Pre-order"),
    ])

    results = service.recommend("lemari")

    assert [item.product_id for item in results] == [1, 3]
    assert len(results) <= 3
    assert all(item.stock_status == "Tersedia" for item in results)


def test_recommend_deduplicates_product_ids_and_handles_empty_query():
    rows = [product(1, "Lemari Jati"), product(1, "Lemari Jati")]
    service = ProductService(fetch_rows=lambda query: rows)

    assert service.recommend("   ") == []
    assert [item.product_id for item in service.recommend("lemari")] == [1]


def test_recommend_database_failure_returns_empty_list():
    service = ProductService(fetch_rows=lambda query: (_ for _ in ()).throw(RuntimeError("db down")))

    assert service.recommend("lemari") == []


def test_recommend_uses_configured_cache_ttl():
    fetch_rows = Mock(return_value=[product(1, "Lemari Jati")])
    service = ProductService(fetch_rows=fetch_rows)

    with patch("app.services.product_service.get_settings") as settings:
        settings.return_value.product_recommendation_limit = 3
        settings.return_value.product_cache_ttl_seconds = 60
        first = service.recommend("lemari")
        second = service.recommend("lemari")

    assert [item.product_id for item in first] == [1]
    assert [item.product_id for item in second] == [1]
    fetch_rows.assert_called_once_with("lemari")


def test_neon_connection_uses_fractional_configured_timeout():
    fake_connection = MagicMock()
    fake_cursor = fake_connection.cursor.return_value.__enter__.return_value
    fake_cursor.fetchall.return_value = []
    fake_connection.__enter__.return_value = fake_connection

    with patch("psycopg.connect", return_value=fake_connection) as connect:
        with patch("app.services.product_service.get_settings") as settings:
            settings.return_value.neon_database_url = "postgresql://test"
            settings.return_value.product_query_timeout_seconds = 2.5
            list(ProductService._fetch_from_neon("lemari"))

    assert connect.call_args.kwargs["connect_timeout"] == 2.5
