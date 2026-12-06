import re
import time
from collections.abc import Callable, Iterable
from typing import Any

from app.config import get_settings
from app.schemas.chat import ProductRecommendation


class ProductService:
    def __init__(self, fetch_rows: Callable[[str], Iterable[dict[str, Any]]] | None = None):
        self._fetch_rows = fetch_rows or self._fetch_from_neon
        self._cache: dict[str, tuple[float, list[ProductRecommendation]]] = {}

    def recommend(self, query: str) -> list[ProductRecommendation]:
        cache_key = query.strip().lower()
        cached = self._cache.get(cache_key)
        if cached and time.monotonic() - cached[0] <= get_settings().product_cache_ttl_seconds:
            return cached[1]

        terms = self._terms(query)
        if not terms:
            return []
        try:
            rows = self._fetch_rows(query)
        except Exception:
            return []
        ranked: dict[int, tuple[float, dict[str, Any]]] = {}
        for row in rows:
            if row.get("stock_status") != "Tersedia":
                continue
            product_id = int(row["id"])
            text = " ".join(str(row.get(field) or "") for field in ("name", "category", "description", "material")).lower()
            score = sum(1 for term in terms if term in text) + (0.25 if row.get("featured") else 0)
            if score and (product_id not in ranked or score > ranked[product_id][0]):
                ranked[product_id] = (score, row)
        rows = [row for _, row in sorted(ranked.values(), key=lambda item: (-item[0], not item[1].get("featured", False), item[1]["id"]))[: get_settings().product_recommendation_limit]]
        result = [self._map_row(row) for row in rows]
        self._cache[cache_key] = (time.monotonic(), result)
        return result

    @staticmethod
    def _terms(query: str) -> set[str]:
        return {word for word in re.findall(r"[\w]+", query.lower()) if len(word) > 2}

    @staticmethod
    def _map_row(row: dict[str, Any]) -> ProductRecommendation:
        images = row.get("images") if isinstance(row.get("images"), list) else []
        created_at = row.get("created_at")
        return ProductRecommendation(
            product_id=int(row["id"]), name=str(row["name"]), category=str(row["category"]), price=int(row["price"]),
            image=str(row.get("image") or ""), images=[str(image) for image in images], description=str(row.get("description") or ""),
            material=str(row.get("material") or ""), production_time=str(row.get("production_time") or ""), stock_status=str(row.get("stock_status") or ""),
            featured=bool(row.get("featured")), created_at=created_at.isoformat() if hasattr(created_at, "isoformat") else str(created_at or ""),
        )

    @staticmethod
    def _fetch_from_neon(query: str) -> Iterable[dict[str, Any]]:
        settings = get_settings()
        if not settings.neon_database_url:
            return []
        import psycopg
        with psycopg.connect(settings.neon_database_url, connect_timeout=settings.product_query_timeout_seconds) as connection:
            with connection.cursor(row_factory=psycopg.rows.dict_row) as cursor:
                cursor.execute("""SELECT id, name, category, price, image, images, description, material, production_time, stock_status, featured, created_at FROM products WHERE stock_status = %s""", ("Tersedia",))
                return cursor.fetchall()


product_service = ProductService()
