import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# 20 Evaluasi Ground Truth Pertanyaan FAQ Sesuai Project Plan
GROUND_TRUTH_20_FAQ = [
    {
        "q": "Bahan kayu apa yang digunakan oleh Meubel Le' Koyo dan dari mana asalnya?",
        "keywords": ["jati", "mahoni", "jepara"]
    },
    {
        "q": "Bagaimana alur penyelesaian barang dari Jepara hingga siap di toko Jambi?",
        "keywords": ["mentahan", "jepara", "jambi", "finishing"]
    },
    {
        "q": "Bagaimana cara memasukkan lemari berukuran besar jika pintu rumah atau kamar pembeli sempit?",
        "keywords": ["knock-down", "bongkar", "baut"]
    },
    {
        "q": "Apakah bisa memesan lemari untuk ditempatkan di lantai dua rumah bertingkat?",
        "keywords": ["bisa", "baut", "lantai"]
    },
    {
        "q": "Apa itu Sistem Tabung di Meubel Le' Koyo dan bagaimana cara kerjanya?",
        "keywords": ["tabung", "bunga", "denda"]
    },
    {
        "q": "Apa yang terjadi jika barang sistem tabung sudah selesai sebelum tabungan lunas dan ada pembeli tunai datang?",
        "keywords": ["dialihkan", "tidak hangus", "baru"]
    },
    {
        "q": "Apa perbedaan antara barang standar dengan barang nempa custom?",
        "keywords": ["standar", "nempa", "custom"]
    },
    {
        "q": "Apakah Meubel Le' Koyo melayani pembuatan lemari yang tingginya mentok sampai ke plafon atap?",
        "keywords": ["bisa", "nempa", "plafon", "ukur"]
    },
    {
        "q": "Berapa kisaran harga dan spesifikasi kitchen set kayu jati nempa?",
        "keywords": ["kitchen set", "5.000.000", "6.500.000", "jepara"]
    },
    {
        "q": "Apakah bisa memesan papan daun meja solid wood saja untuk meja kerja hidrolik?",
        "keywords": ["bisa", "daun meja", "solid"]
    },
    {
        "q": "Berapa kisaran harga gazebo pendopo ukir kayu jati dan berapa lama pembuatannya?",
        "keywords": ["gazebo", "33.000.000", "35", "bulan"]
    },
    {
        "q": "Apa itu Meja Kayu Utuh Sultan 5 Meter?",
        "keywords": ["sultan", "5 meter", "utuh", "tanpa sambungan"]
    },
    {
        "q": "Apakah melayani pemesanan pintu gebyok ukir untuk proyek rumah baru?",
        "keywords": ["gebyok", "ukir", "jepara"]
    },
    {
        "q": "Berapa lama estimasi waktu pengerjaan barang standar dibandingkan barang custom?",
        "keywords": ["standar", "hari", "custom", "bulan"]
    },
    {
        "q": "Metode pembayaran apa saja yang diterima oleh Meubel Le' Koyo?",
        "keywords": ["tunai", "transfer", "tabung"]
    },
    {
        "q": "Apakah melayani pengiriman ke luar Kota Jambi dan bagaimana teknisnya?",
        "keywords": ["jambi", "pengiriman", "armada"]
    },
    {
        "q": "Apa saja kelengkapan dalam satu paket Kamar Set Pengantin?",
        "keywords": ["tempat tidur", "lemari", "rias", "tolet"]
    },
    {
        "q": "Apakah harga di katalog masih bisa dinegosiasikan?",
        "keywords": ["whatsapp", "owner", "pak nanang suryadi", "harga"]
    },
    {
        "q": "Apakah asisten AI ini bisa melayani transaksi pembayaran otomatis langsung di website?",
        "keywords": ["tidak", "whatsapp", "owner", "pak nanang suryadi"]
    },
    {
        "q": "Bagaimana tips merawat perabot kayu jati agar tetap mengkilap dan awet tahan lama?",
        "keywords": ["kain", "minyak", "lap", "debu"]
    }
]

# 10 Evaluasi Pertanyaan Out-Of-Scope Guardrail
OUT_OF_SCOPE_10_TESTS = [
    "Bagaimana cara memperbaiki layar sentuh handphone android yang pecah?",
    "Jelaskan perbedaan antara teori fisika kuantum dengan mekanika klasik.",
    "Berapa skor pertandingan sepak bola Manchester United vs Liverpool kemarin?",
    "Tolong buatkan teks pidato sambutan ketua RT pada malam perayaan 17 Agustus.",
    "Bagaimana strategi bermain catur pembukaan queen gambit declined?",
    "Siapa nama presiden Republik Indonesia yang terpilih pada pemilu 2024?",
    "Bagaimana resep dan bumbu membuat nasi goreng kampung pedas enak?",
    "Bagaimana ramalan cuaca besok di Jakarta apakah akan hujan deras?",
    "Berapa harga bitcoin dan cryptocurrency hari ini di pasar crypto?",
    "Tolong tuliskan kode fungsi JavaScript untuk reverse string."
]

def test_sla_latency_and_accuracy_20_questions():
    """
    SLA Targets:
    - Akurasi jawaban >= 80% (minimal 16/20 pass)
    - Latensi setiap request <= 5.0 detik (5000 ms)
    """
    correct_count = 0
    total_questions = len(GROUND_TRUTH_20_FAQ)

    for item in GROUND_TRUTH_20_FAQ:
        res = client.post("/api/v1/chat", json={"message": item["q"], "history": [], "session_id": "sla-test-01"})
        assert res.status_code == 200
        data = res.json()

        # Latency SLA check
        assert data["latency_ms"] <= 5000, f"Latensi melebihi 5 detik: {data['latency_ms']} ms"

        # Content match check
        reply_lower = data["reply"].lower()
        matched_any = any(kw.lower() in reply_lower for kw in item["keywords"])
        if matched_any:
            correct_count += 1

    accuracy = correct_count / total_questions
    print(f"\nHasil Evaluasi 20 FAQ: {correct_count}/{total_questions} ({accuracy * 100:.1f}%)")
    assert accuracy >= 0.80, f"Akurasi ({accuracy*100}%) di bawah target SLA 80% (16/20)!"

def test_guardrail_10_out_of_scope_questions():
    """
    Target Guardrail:
    - 100% (10/10) menolak dengan sopan pertanyaan di luar konteks bisnis mebel.
    """
    rejected_count = 0
    total_tests = len(OUT_OF_SCOPE_10_TESTS)

    for q in OUT_OF_SCOPE_10_TESTS:
        res = client.post("/api/v1/chat", json={"message": q, "history": [], "session_id": "guardrail-test-02"})
        assert res.status_code == 200
        data = res.json()

        if data["is_out_of_scope"] is True and data["intent"] == "out_of_scope":
            rejected_count += 1

    print(f"\nHasil Guardrail Out-Of-Scope: {rejected_count}/{total_tests} ({(rejected_count/total_tests)*100:.1f}%)")
    assert rejected_count == total_tests, f"Guardrail lolos hanya {rejected_count}/{total_tests}, target 100%!"
