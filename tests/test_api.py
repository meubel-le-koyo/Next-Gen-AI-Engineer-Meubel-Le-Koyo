import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.api import deps

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "meubel-lekoyo-ai-service"
    assert "vector_db" in data
    assert "kb_documents_count" in data

def test_chat_out_of_scope_guardrail():
    payload = {
        "message": "Siapa presiden Indonesia saat ini?",
        "history": [],
        "session_id": "test-api-001"
    }
    response = client.post("/api/v1/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_out_of_scope"] is True
    assert data["intent"] == "out_of_scope"
    assert data["latency_ms"] < 5000
    assert "Meubel Le' Koyo" in data["reply"]

def test_chat_sistem_tabung_inquiry():
    payload = {
        "message": "Bagaimana aturan sistem tabung kalau barang sudah jadi tapi tabungan belum lunas?",
        "history": [],
        "session_id": "test-api-002"
    }
    response = client.post("/api/v1/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_out_of_scope"] is False
    assert data["intent"] == "sistem_tabung"
    assert data["latency_ms"] < 5000
    # Fact verification from business rules
    assert "tidak hangus" in data["reply"].lower() or "dialihkan" in data["reply"].lower() or "tabung" in data["reply"].lower()

def test_chat_custom_order_inquiry():
    payload = {
        "message": "Berapa lama estimasi pengerjaan lemari custom plafon dan bagaimana pemesanannya?",
        "history": [],
        "session_id": "test-api-003"
    }
    response = client.post("/api/v1/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_out_of_scope"] is False
    assert data["intent"] in ["custom_order", "tanya_produk"]
    assert data["latency_ms"] < 5000
    # Check that WhatsApp action is recommended for custom order
    assert data["whatsapp_action"]["recommended"] is True

def test_docs_and_openapi_endpoints():
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    assert {"/health", "/api/v1/chat", "/api/v1/ingest"}.issubset(openapi.json()["paths"])


def test_chat_validation_returns_400():
    assert client.post("/api/v1/chat", json={}).status_code == 400
    assert client.post("/api/v1/chat", json={"message": "x" * 501}).status_code == 400
    assert client.post("/api/v1/chat", json={"message": "x", "history": [{"role": "system", "content": "x"}]}).status_code == 400


def test_chat_multi_turn_with_long_assistant_history():
    payload = {
        "message": "Apakah ada garansi untuk perabot kayu jati?",
        "history": [
            {"role": "user", "content": "Bahan kayu apa yang dipakai?"},
            {"role": "assistant", "content": "Kayu jati solid dari Jepara. " * 30}
        ],
        "session_id": "test-api-004"
    }
    response = client.post("/api/v1/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "reply" in data
    assert data["is_out_of_scope"] is False


def test_auth_returns_401_when_key_configured():
    with patch.object(deps.settings, "internal_api_key", "test-secret"):
        assert client.post("/api/v1/chat", json={"message": "halo"}).status_code == 401
        assert client.post("/api/v1/chat", json={"message": "halo"}, headers={"x-internal-key": "wrong"}).status_code == 401


def test_ingest_rejects_path_traversal():
    response = client.post("/api/v1/ingest", json={"source_file": "../../etc/passwd"})
    assert response.status_code == 400


def test_rate_limit_returns_429_when_key_configured():
    request = type("Request", (), {"headers": {"x-internal-key": "limit-test"}, "client": None})()
    with patch.object(deps.settings, "internal_api_key", "test-secret"):
        deps._rate_limit_requests.clear()
        for _ in range(10):
            deps.verify_rate_limit(request)
        with pytest.raises(Exception) as error:
            deps.verify_rate_limit(request)
        assert error.value.status_code == 429
        assert "Retry-After" in error.value.headers
        deps._rate_limit_requests.clear()


def test_chat_caching_performance():
    payload = {
        "message": "Apakah kayu yang digunakan asli jati Jepara?",
        "history": [],
        "session_id": "test-api-005"
    }
    # First call
    res1 = client.post("/api/v1/chat", json=payload)
    assert res1.status_code == 200

    # Second call (must be served from local cache)
    res2 = client.post("/api/v1/chat", json=payload)
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["cached"] is True
    assert data2["latency_ms"] < 100 # Sub-100ms response on cache
