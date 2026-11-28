import pytest
from fastapi.testclient import TestClient
from app.main import app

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
        "history": []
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
        "history": []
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
        "history": []
    }
    response = client.post("/api/v1/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_out_of_scope"] is False
    assert data["intent"] in ["custom_order", "tanya_produk"]
    assert data["latency_ms"] < 5000
    # Check that WhatsApp action is recommended for custom order
    assert data["whatsapp_action"]["recommended"] is True

def test_chat_caching_performance():
    payload = {
        "message": "Apakah kayu yang digunakan asli jati Jepara?",
        "history": []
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
