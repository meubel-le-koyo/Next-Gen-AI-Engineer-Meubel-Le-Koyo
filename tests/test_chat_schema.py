from app.schemas.chat import ChatResponse


def test_chat_response_defaults_to_empty_products():
    response = ChatResponse(
        reply="ok",
        intent="tanya_produk",
        is_out_of_scope=False,
        whatsapp_action={"recommended": False},
        latency_ms=1,
    )

    assert response.products == []


def test_product_recommendation_preserves_database_fields():
    response = ChatResponse(
        reply="ok",
        intent="tanya_produk",
        is_out_of_scope=False,
        whatsapp_action={"recommended": False},
        latency_ms=1,
        products=[
            {
                "product_id": 42,
                "name": "Lemari Jati",
                "category": "Lemari",
                "price": 12000000,
                "image": "main.jpg",
                "images": ["main.jpg"],
                "description": "Kayu jati solid",
                "material": "Kayu Jati Solid",
                "production_time": "2 bulan",
                "stock_status": "Tersedia",
                "featured": True,
                "created_at": "2026-01-01T00:00:00Z",
            }
        ],
    )

    assert response.products[0].product_id == 42
    assert response.products[0].price == 12000000
    assert response.products[0].images == ["main.jpg"]
