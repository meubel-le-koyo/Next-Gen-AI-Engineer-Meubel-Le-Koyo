# AI Chatbot Microservice — Meubel Le' Koyo (Jambi)

> **Program Asah 2026 led by Dicoding supported by GoTo**  
> **Tim Capstone A26-CS019**  
> **Next Gen AI Engineer:** Ahmad Sefriadi (`AE614B6Y0107`) & Nabilla Puti Jasmine (`AE128B6X1308`)

Microservice REST API berbasis **FastAPI**, **ChromaDB**, dan **Google Gemini API** dengan arsitektur RAG (*Retrieval-Augmented Generation*) untuk melayani pertanyaan calon pelanggan katalog daring Meubel Le' Koyo secara akurat, sopan, dan solutif.

---

## 🚀 Tech Stack
- **Bahasa:** Python 3.10+ (disarankan Python 3.11)
- **Web Framework:** FastAPI + Uvicorn
- **Vector Database:** ChromaDB (penyimpanan persisten lokal di `data/chroma_db/`)
- **LLM Engine:** Google Gemini API (`gemini-1.5-flash` dengan fallback `gemini-1.5-pro` & rule-based FAQ synthesis)
- **Embedding & RAG:** ChromaDB Embedding & Semantic Chunking
- **Validasi Data:** Pydantic v2
- **Testing:** Pytest & FastAPI TestClient

---

## 📁 Struktur Direktori
```text
ai-service/
├── app/
│   ├── main.py                  # Entrypoint FastAPI, CORS, auto-ingest lifespan
│   ├── config.py                # Pydantic Settings & environment variables
│   ├── api/
│   │   ├── deps.py              # Auth header validation (x-internal-key)
│   │   └── v1/
│   │       ├── health.py        # GET /health
│   │       ├── chat.py          # POST /api/v1/chat
│   │       └── ingest.py        # POST /api/v1/ingest
│   ├── schemas/
│   │   ├── chat.py              # Pydantic schemas ChatRequest & ChatResponse
│   │   └── ingest.py            # Pydantic schemas IngestRequest & IngestResponse
│   ├── services/
│   │   ├── rag_service.py       # Orchestrator RAG (cache -> guardrail -> chroma -> LLM -> WA action)
│   │   ├── gemini_service.py    # Google Gemini client + multi-level fallback
│   │   ├── vector_store.py      # ChromaDB client & indexing pipeline
│   │   ├── cache_service.py     # Local LRU/FIFO in-memory cache (<50ms response)
│   │   └── guardrail_service.py # Intent classifier (4 kelas) & out-of-scope detector
│   └── core/
│       └── prompts.py           # System prompt ketat aturan bisnis & template RAG
├── data/
│   ├── raw/                     # Dataset FAQ, intent, & transaksi asli
│   └── chroma_db/               # Direktori persistensi ChromaDB
├── tests/
│   ├── test_api.py              # Unit testing endpoint API
│   └── test_rag_eval.py         # Evaluasi 20 FAQ (target SLA >= 80%) & 10 guardrail (100%)
├── static/
│   └── index.html               # Web interface interaktif untuk testing langsung chatbot
├── .env.example                 # Template variabel lingkungan
├── requirements.txt             # Dependensi Python
└── run.sh                       # Script shortcut setup & startup
```

---

## ⚡ Panduan Instalasi & Menjalankan

### Cara 1: Menggunakan Script Otomatis
```bash
cd ai-service
chmod +x run.sh
./run.sh
```

### Cara 2: Langkah Manual
1. **Buat dan aktifkan virtual environment (Python 3.11):**
   ```bash
   cd ai-service
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Instal dependensi:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. **Konfigurasi Environment:**
   ```bash
   cp .env.example .env
   # Buka .env lalu isi GEMINI_API_KEY jika ada.
   # Jika GEMINI_API_KEY kosong, sistem otomatis memakai fallback rule-based FAQ synthesis (0 halusinasi).
   ```

4. **Jalankan server:**
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

5. **Akses antarmuka & dokumentasi:**
   - **Interactive Chatbot Tester UI:** [http://localhost:8000](http://localhost:8000)
   - **Swagger / OpenAPI Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)
   - **Redoc Docs:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 📡 Kontrak REST API

### 1. `POST /api/v1/chat`
Endpoint utama untuk integrasi Frontend React & Backend Express.

**Request:**
```json
{
  "message": "Berapa lama estimasi pembuatan lemari custom plafon?",
  "history": []
}
```

**Response (200 OK):**
```json
{
  "reply": "Untuk barang pesanan khusus (nempa) standar seperti lemari plafon, estimasi waktu pengerjaan membutuhkan 30 - 45 hari kerja...",
  "intent": "custom_order",
  "is_out_of_scope": false,
  "sources": [
    {
      "id_faq": "FAQ-08",
      "topik": "Lemari Plafon Custom",
      "score": 0.88
    }
  ],
  "whatsapp_action": {
    "recommended": true,
    "phone": "6281234567890",
    "url": "https://wa.me/6281234567890?text=Halo%20Pak%20Lik..."
  },
  "cached": false,
  "latency_ms": 1150
}
```

### 2. `POST /api/v1/ingest`
Mengindeks ulang dokumen FAQ dari `data/raw/dataset_faq_rag.csv` ke ChromaDB.

**Request:**
```json
{
  "source_file": "dataset_faq_rag.csv",
  "force_reindex": true
}
```

### 3. `GET /health`
Pemeriksaan koneksi dan jumlah dokumen pada Vector DB.

---

## 🧪 Pengujian & Evaluasi SLA
Jalankan pengujian otomatis:
```bash
pytest tests/ -v
```
Pengujian mencakup:
1. **`test_api.py`:** Uji fungsional health check, auth middleware, intent routing, dan local caching.
2. **`test_rag_eval.py`:**
   - Evaluasi 20 pertanyaan uji FAQ ground truth (SLA: akurasi $\ge 80\%$, latensi $\le 5$ detik).
   - Evaluasi 10 pertanyaan out-of-scope (SLA: $100\%$ penolakan sopan).
