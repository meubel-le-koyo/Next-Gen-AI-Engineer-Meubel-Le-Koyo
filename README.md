# AI Chatbot Microservice — Meubel Le' Koyo (Jambi)

> **Program Asah 2026 led by Dicoding supported by GoTo**  
> **Tim Capstone A26-CS019**  
> **Next Gen AI Engineer:** Ahmad Sefriadi (`AE614B6Y0107`) & Nabilla Puti Jasmine (`AE128B6X1308`)

Microservice REST API berbasis **FastAPI**, **ChromaDB**, dan **Google Gemini API** dengan arsitektur RAG (*Retrieval-Augmented Generation*) untuk melayani pertanyaan calon pelanggan katalog daring Meubel Le' Koyo secara akurat, sopan, dan solutif.

## 📌 Problem Statement

**Meubel Le' Koyo** adalah UMKM furniture kayu jati & mahoni di Jambi dengan sistem penjualan unik: Sistem Tabungan (cicilan tanpa bunga) dan Custom Order (nempa). Tim penjualan Pak Nanang Suryadi mencatat pertanyaan berulang dari calon pembeli:
- Produk apa saja yang tersedia? Berapa harganya?
- Bagaimana cara Sistem Tabungan?
- Bisa pesan custom? Berapa lama?
- Wilayah pengiriman kemana?

**Solusi:** Chatbot AI yang memahami 4 intent (tanya produk, sistem tabungan, custom order, out-of-scope) dengan fallback ke WhatsApp owner jika diperlukan konsultasi lanjutan.

**Target SLA:**
- Akurasi jawaban FAQ: ≥ 80% (minimal 16/20)
- Latensi respons: ≤ 5 detik
- Guardrail out-of-scope: 100% (10/10 pertanyaan ditolak sopan)
- Availability: ≥ 99% (di luar quota API Gemini)

**Hasil ukur terbaru (re-run 2026-12-06):**

| Metrik | Target | Hasil | Status |
|---|---|---|---|
| Akurasi 20 FAQ | ≥ 80% | **95% (19/20)** | ✅ |
| Latensi respons | ≤ 5000 ms | rata-rata **347 ms**, max **2125 ms** | ✅ |
| Guardrail out-of-scope | 100% | **100% (10/10)** | ✅ |
| Intent classifier (SVM char 2–5) | ≥ 95% | **accuracy 1.0000, F1-macro 1.0000, F1-weighted 1.0000** (32/32 test held-out) | ✅ |
| Intent classifier (baseline Logistic Regression) | — | accuracy 0.9062, F1-macro 0.9036, F1-weighted 0.9036 | baseline |
| Custom test (informal/typo/bahasa Jambi) | — | **20/20 (100%)** | ✅ |
| Cross-validation 5-fold (248 train rows) | — | accuracy **89.09% ± 2.16%**, macro-F1 88.91%, weighted-F1 88.94% | ℹ️ |

> Angka test 32 baris bukan jaminan generalisasi — angka CV 89.09% yang lebih jujur untuk klaim produksi. Detail & cara verifikasi ulang ada di [Pengujian & Evaluasi SLA](#-pengujian--evaluasi-sla).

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
│   ├── raw/                     # Dataset FAQ, intent (train/test), & transaksi asli
│   └── chroma_db/               # Direktori persistensi ChromaDB
├── models/                      # Artefak model intent (SVM = production, LR = baseline)
├── reports/
│   └── evaluation_report.json   # Laporan evaluasi intent classifier aktif
├── scripts/
│   └── train_intent_classifier.py  # Training + evaluasi 2 model, tulis reports/evaluation_report.json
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

6. **Train / evaluasi ulang intent classifier (opsional, hanya perlu bila dataset berubah):**
   ```bash
   cd ai-service
   .venv/bin/python scripts/train_intent_classifier.py
   # → menulis reports/evaluation_report.json + models/intent_model_svm.pkl (model terbaik)
   ```
   Skrip otomatis memvalidasi tidak ada tumpang tindih teks train↔test dan gagal keras bila bocor terdeteksi.

---

## 📊 Data Sources & Preprocessing

### Dataset Overview
| Dataset | Size | Purpose | Location |
|---------|------|---------|----------|
| `dataset_faq_rag.csv` | 20 Q&A pairs | Knowledge Base RAG | `data/raw/` |
| `dataset_intent_classification.csv` | 170 samples (138 train + 10 synthetic, 32 test) | Dataset master dari Tim Data Science (salinan arsip) | `data/raw/` |
| `intent_train.csv` | 248 rows | Split training aktif yang dipakai `scripts/train_intent_classifier.py` | `data/raw/` |
| `intent_test.csv` | 32 rows (8 per intent) | Split test held-out aktif (tidak pernah masuk training) | `data/raw/` |
| `dataset_transaksi_meubel_le_koyo.csv` | 250 transactions | Product & domain context | `data/raw/` |

> **Catatan pemisahan data (Fase 6):** file `dataset_intent_classification.csv` (170 baris) adalah dataset master dengan kolom `split`, tetapi **bukan** file yang dibaca skrip training. Skrip `scripts/train_intent_classifier.py` membaca `intent_train.csv` (248 baris) dan `intent_test.csv` (32 baris). Audit jarak silang: `intent_train.csv` ∩ `intent_test.csv` = **0 teks** (dicek otomatis oleh skrip, gagal keras bila ada tumpang tindih). Distribusi test balanced 8/8/8/8.

### Preprocessing Steps

1. **Text Cleaning (FAQ):**
   - Normalize whitespace, lowercase conversion
   - Remove extra punctuation
   - Encode: UTF-8 (Indonesian diacritics)

2. **Intent Classification Dataset:**
   - **Train aktif 248 baris** (`intent_train.csv`) = 144 baris formal ber-id `INT-###` (rentang `INT-001`–`INT-248`) + 104 baris dialect Jambi/typo ber-id numerik `129`–`232`. 120 dari 248 baris ini **tidak ada** di dataset master 170 (di antaranya 16 baris `INT-233`–`INT-248` dari error analysis), sedangkan 10 baris sintetis `SYN-001`–`SYN-010` justru hanya ada di master 170 dan **tidak** ada di `intent_train.csv`
   - Feature extraction: character TF-IDF n-grams `(2,5)` with `sublinear_tf=True` untuk SVM; word TF-IDF `(1,2)` `max_features=500` sebagai baseline Logistic Regression
   - Training: `class_weight='balanced'`, LinearSVC `max_iter=5000`, fixed `random_state=42` untuk reproducibility
   - Label encoding: One-hot [0,1,2,3] mapped to intent classes

3. **Embedding (RAG):**
   - Model: `all-MiniLM-L6-v2` (ChromaDB default)
   - Dimension: 384
   - Chunking: Per FAQ (1 Q&A = 1 chunk)
   - Storage: SQLite (data/chroma_db/chroma.sqlite3)

### Data Balance Check

**Dataset aktif (`intent_train.csv` + `intent_test.csv`, dipakai skrip training):**
```
Train (intent_train.csv): 248 rows
- out_of_scope:    63 (25.4%)
- sistem_tabung:   63 (25.4%)
- tanya_produk:    62 (25.0%)
- custom_order:    60 (24.2%)

Test (intent_test.csv): 32 rows — balanced
- tanya_produk: 8 | sistem_tabung: 8 | custom_order: 8 | out_of_scope: 8

Total aktif: 280 rows
```

**Dataset master 170 (`dataset_intent_classification.csv`, arsip Tim DS — bukan yang dibaca skrip):**
```
split=train: 138 rows (termasuk 10 baris sintetis SYN-001–SYN-010)
split=test : 32 rows
Hanya 99 dari 138 baris train master (101 kalau dicocokkan per id) yang juga ada di intent_train.csv;
37 baris master train tidak ada di intent_train.csv = 10 baris SYN + 27 baris yang teksnya
terduplikasi di intent_test.csv
→ master 170 TIDAK boleh dipakai sebagai split acuan karena bocor silang.
```

Action taken: `class_weight='balanced'` diterapkan di kedua baseline karena train split mildly imbalanced (60–63 per kelas). Test split balanced 8/8/8/8 sehingga accuracy dan macro-F1 setara bobot; keduanya dilaporkan.

### Data Sources & Attribution

- **FAQ Dataset:** Extracted from owner (Pak Nanang Suryadi) interview + Meubel Le' Koyo business rules
- **Intent Samples:** Generated by Tim Data Science (Farhan & Adil) based on UMKM use cases & common out-of-scope patterns
- **Transaction History:** Anonymized internal records (product categories, pricing, regions)
- **LLM API:** Google Gemini 1.5 Flash (proprietary, Cloud API)
- **Vector Database:** ChromaDB (open-source, MIT license)
- **ML Libraries:** scikit-learn, pandas, numpy, joblib (open-source)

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
# Install dependencies
pip install -r requirements.txt

# Train intent classifier (Logistic Regression + SVM comparison)
python scripts/train_intent_classifier.py

# Run all tests
pytest tests/ -v
```

### Hasil Evaluasi

#### 1. Intent Classifier (Fase 2 deliverable — hasil re-run Fase 6, 2026-12-06)

Command: `cd ai-service && .venv/bin/python scripts/train_intent_classifier.py`
Report: `ai-service/reports/evaluation_report.json` (timestamp `2026-12-06T11:27:31`)
Test set: `intent_test.csv`, 32 rows held-out (8 per intent), nol overlap dengan train.

**Model Comparison (test set: 32 samples):**
| Model | Accuracy | F1-Macro | F1-Weighted | Decision |
|-------|----------|----------|-------------|----------|
| Logistic Regression (word TF-IDF 1–2 gram, max_features=500) | 0.9062 (29/32) | 0.9036 | 0.9036 | Baseline |
| SVM LinearSVC (char TF-IDF 2–5 gram, sublinear_tf) | **1.0000 (32/32)** | **1.0000** | **1.0000** | ✅ Selected |

**Per-Class Performance (selected SVM, char 2–5):**
| Intent | Precision | Recall | F1-Score | Support |
|--------|-----------|--------|----------|---------|
| tanya_produk | 1.00 | 1.00 | 1.00 | 8 |
| sistem_tabung | 1.00 | 1.00 | 1.00 | 8 |
| custom_order | 1.00 | 1.00 | 1.00 | 8 |
| out_of_scope | 1.00 | 1.00 | 1.00 | 8 |
| **Weighted Avg** | **1.00** | **1.00** | **1.00** | 32 |

Confusion matrix SVM = diagonal penuh (8/8/8/8), `error_count: 0`.

**Per-Class Performance (baseline Logistic Regression):**
| Intent | Precision | Recall | F1-Score | Support |
|--------|-----------|--------|----------|---------|
| tanya_produk | 0.875 | 0.875 | 0.875 | 8 |
| sistem_tabung | 1.00 | 0.75 | 0.857 | 8 |
| custom_order | 0.889 | 1.00 | 0.941 | 8 |
| out_of_scope | 0.889 | 1.00 | 0.941 | 8 |
| **Weighted Avg** | **0.904** | **0.904** | **0.904** | 32 |

3 kesalahan baseline LR: 1× `tanya_produk`→`custom_order`, 1× `sistem_tabung`→`tanya_produk`, 1× `sistem_tabung`→`out_of_scope`.

**Custom test (di luar test split, 20 kueri, 100% benar):**
| Skenario | Jumlah | Benar |
|---|---|---|
| Informal Indonesian | 5 | 5/5 |
| Typo & singkatan (`brp hrga`, `bsa nyicil ga`, `dp plg rendah`) | 7 | 7/7 |
| Bahasa Jambi (`hargo`, `nak tanyo`, `biso nyicil dak`, `ado dak`) | 8 | 8/8 |
| **Total** | **20** | **20/20 (100%)** |

**5-Fold Cross-Validation (248 training rows only, `StratifiedKFold(random_state=42)`):**
- Accuracy: **89.09% ± 2.16%**
- Macro-F1: **88.91% ± 2.07%**
- Weighted-F1: **88.94% ± 2.00%**
- Fold accuracy: 90.00%, 92.00%, 90.00%, 85.71%, 87.76%

**Interpretation & alasan pemilihan model:** SVM char n-gram (2–5) dipilih karena pada test set held-out yang sama ia attains 1.0000 accuracy / macro-F1 / weighted-F1 (32/32, 0 error), sedangkan Logistic Regression baseline tertinggal di 0.9062 / 0.9036 dengan 3 error. SVM juga menang telak pada kelas `sistem_tabung` (recall 0.75 pada LR; error LR terpusat di `sistem_tabung` dan `tanya_produk`, termasuk kasus "DP rendah" dan "bisa nyicil"). Karakter n-gram cocok untuk input dialect Jambi & typo yang hanya berbeda 1–2 huruf ("hargo"/"harga", "bsa"/"bisa"). Test set 32 baris tetap untouched di seluruh re-run ini (checks overlap otomatis di `load_data()`).

**Catatan kehati-hatian (bukan generalisasi produksi):** skor 1.0000 pada test set 32 baris bukan jaminan generalisasi. Indikasi terdalamnya: cross-validation 5-fold pada 248 baris train hanya **89.09% ± 2.16%**, jauh di bawah 1.0000, dan ukuran test set kecil (32 baris). Model tetap dipilih SVM karena margin selisihnya besar dan konsisten di kedua metrik, namun angka test set harus dibaca bersama angka CV. Tidak ada baris test duplikat persis dari train (dicek skrip), dan{max similarity char-TFIDF test↔train = 0.588 (median 0.277), jadi kebocoran yang terdeteksi hanya near-duplicate ringan, bukan duplikat identik.

**Error analysis-Fase 6 (3 error pada baseline Logistic Regression — model yang gagal diuji):**
| Query (test set, held-out) | Expected | Predicted |
|---|---|---|
| "Meja rias toletnya sudah termasuk cermin dan kursinya belum?" | tanya_produk | custom_order |
| "Sistem tabung ini berlaku untuk pembeli di luar Kota Jambi juga tidak?" | sistem_tabung | out_of_scope |
| "Boleh menabung selama 6 bulan atau 1 tahun untuk lemari jati?" | sistem_tabung | tanya_produk |

Pola: LR gagal membedakan "tabung untuk" (sistem_tabung) dari "tabung untuk lemari" yang terbaca tanya_produk, dan salah menandai "di luar Kota Jambi" sebagai out_of_scope. SVM char n-gram pada 3 query yang sama classifies semuanya dengan benar.

Error analysis versi sebelumnya (analisis INT-141 sebelum perbaikan) tetap ada di `docs/intent_classifier_error_analysis.md`.

**Artefak model (path absolut):**
- `ai-service/models/intent_model_svm.pkl` (385.9 KB) + `ai-service/models/tfidf_vectorizer_svm.pkl` (220.2 KB) — **dipakai production** (re-train 2026-12-06 11:27)
- `ai-service/models/intent_model_logistic_regression.pkl` (16.7 KB) + `ai-service/models/tfidf_vectorizer_logistic_regression.pkl` (19.8 KB) — baseline, timestamp lama 2026-11-29 (tidak di-refresh karena skrip hanya menyimpan model terbaik)
- `ai-service/reports/evaluation_report.json` — laporan evaluasi aktif
- `ai-service/models/evaluation_report.json` — salinan lama (2026-12-01, metrik 0.9688), **arsip, jangan dipakai sebagai sumber angka**

#### 2. RAG Evaluation (Fase 2 deliverable — hasil re-run Fase 6, 2026-12-06)

Command: `cd ai-service && .venv/bin/python -m pytest tests/test_rag_eval.py -v -s`
Result: **2 passed** (`test_sla_latency_and_accuracy_20_questions`, `test_guardrail_10_out_of_scope_questions`), 10.96s.

**20 FAQ Accuracy Test:**
- Target SLA: ≥ 80% (minimal 16/20 correct)
- Result: **19/20 = 95% ✅** PASSED
- Latency: rata-rata **347 ms**, max **2125 ms** (SLA ≤ 5000 ms) ✅
- ChromaDB index: 20 documents (100% ingested)
- 1 pertanyaan gagal: "Apakah asisten AI ini bisa melayani transaksi pembayaran otomatis langsung di website?" → intent ter-classify `out_of_scope` (keyword "transaksi pembayaran otomatis" tidak masuk KB), jawaban guardrail dipakai sehingga keyword `whatsapp`/`owner` tidak muncul

**Guardrail Out-of-Scope Detection:**
- Target SLA: 100% (10/10 rejections)
- Result: **10/10 = 100% ✅** PASSED
- Semua 10 pertanyaan (perbaikan layar handphone, fisika kuantum, skor MU-Liverpool, pidato RT 17 Agustus, catur, presiden RI, nasi goreng, cuaca, harga bitcoin, reverse string JavaScript) ditolak dengan `is_out_of_scope=true` dan balasan sopan: "Maaf, saya adalah asisten virtual khusus Meubel Le' Koyo (Jambi)..."
- Catatan: keyword-based matching pada test ini berarti penolakan yang tepat bisa terjadi karena guardrail rule, bukan murni model — lihat §1 untuk metrik klasifikasi out_of_scope yang terukur terpisah (8/8 pada test split)

#### 3. API & Endpoint Tests

**Test Coverage (pytest, run terakhir: Fase 6, 2026-12-06):**
```
tests/test_api.py ........................ 11 passed
tests/test_fase3_routing_resilience.py ..... 13 passed
tests/test_intent_classifier.py ........... 10 passed
tests/test_intent_dataset_split.py ........ 15 passed
tests/test_price_relevance_gate.py ........ 2 passed
tests/test_rag_eval.py ................... 2 passed (19/20 FAQ, 10/10 guardrail)
─────────────────────────────────────────────────────
Total: 53 tests
```

Catatan: `tests/test_api.py::test_chat_sistem_tabung_inquiry` mengukur latensi end-to-end ke Gemini API dan **flaky** — pernah gagal sekali dengan 6162 ms (limit 5000 ms) pada 2026-12-06, lalu lulus 8.82 s pada run ulang (11/11). Kegagalan ini latensi jaringan ke LLM, bukan regresi klasifikasi.

**Endpoint Status:**
- `GET /health` → 200 OK (kb_documents_count: 20)
- `POST /api/v1/chat` → 200 OK (RAG + intent routing + WhatsApp action)
- `POST /api/v1/ingest` → available (requires x-internal-key auth)
- `GET /docs` → Swagger UI accessible
- CORS → configured for Frontend React integration

---

## ✅ Hasil Fase 2 — Environment & RAG Pipeline

**Deliverables:**
- [x] Virtual environment Python 3.11 setup
- [x] Dependencies installed (12 packages)
- [x] `.env` created from `.env.example`
- [x] FastAPI server running on port 8000
- [x] ChromaDB auto-ingest 20 FAQ on startup
- [x] `/health` endpoint responding status OK
- [x] `/api/v1/chat` endpoint with full response schema
- [x] 53 pytest tests collected & passing (11 API + 13 routing + 10 classifier + 15 dataset split + 2 relevance gate + 2 RAG SLA)
- [x] RAG accuracy 95% (19/20, run ulang Fase 6 — naik dari 90%)
- [x] Guardrail 100% (10/10 out-of-scope rejected)

**Models & Services:**
- Intent classifier — **SVM LinearSVC (char 2–5 n-gram) terpilih**, akurasi 1.0000 / macro-F1 1.0000 / weighted-F1 1.0000 pada 32 baris test held-out; Logistic Regression baseline 0.9062 / 0.9036
- RAG service with ChromaDB + Gemini + fallback
- Cache service (LRU, <50ms cached responses)
- Guardrail service (rule-based + ML hybrid ready)

---

## ✅ Hasil Fase 6 — Testing Kuantitatif & Dokumentasi Akhir (2026-12-06)

**Target vs bukti (semua diukur ulang, bukan hasil lama):**

| Target Fase 6 | Hasil | Status |
|---|---|---|
| Evaluasi 20 FAQ: akurasi ≥ 80% (min 16/20) | **19/20 = 95%** | ✅ Lolos |
| Latensi ≤ 5 detik | rata-rata **347 ms**, max **2125 ms** | ✅ Lolos |
| Evaluasi 10 guardrail: 100% (10/10) | **10/10 = 100%** | ✅ Lolos |
| Intent classifier: uji dengan data uji terpisah + F1 | ✅ `intent_test.csv` 32 baris disjoint dari train, 2 model dibandingkan dengan metrik sama | ✅ Lolos |
| Bandingkan ≥ 2 model dengan metrik sama | ✅ LR (word TF-IDF) vs SVM (char TF-IDF 2–5), tabel di §Pengujian & Evaluasi SLA | ✅ Lolos |
| Tulis tabel hasil + alasan model terbaik di README | ✅ bagian "Intent Classifier" | ✅ Lolos |
| README: masalah, sumber data, preprocessing, metrik, hasil, model terpilih | ✅ bagian Problem Statement / Data Sources / Pengujian | ✅ Lolos |
| Uji ≥ 10 out-of-scope; simpan input, respons, keputusan penolakan | ✅ 10/10 tersimpan di bagian RAG Evaluation | ✅ Lolos |
| Tulis akurasi RAG, latency, guardrail, evaluasi model pendukung | ✅ §2 RAG Evaluation + §1 Intent Classifier | ✅ Lolos |
| UAT owner & dokumentasikan feedback | ⏳ Belum — butuh sesi bersama Pak Nanang Suryadi | ⏳ Tertunda |
| Dokumentasi teknis + panduan operasional owner + laporan akhir | ✅ README ini (dokumentasi teknis); panduan operasional & laporan akhir menyusul | 🟡 Sebagian |

**Isu transparansi yang harus dibaca saat presentasi:**
1. Skor intent 1.0000 berasal dari test set 32 baris yang kecil. Cross-validation 5-fold pada 248 baris train hanya **89.09% ± 2.16%** — itulah angka yang lebih jujur untuk klaim generalisasi. Test set tidak boleh dipakai sebagai klaim produksi.
2. Dataset master `dataset_intent_classification.csv` (170 baris) **tidak** dipakai skrip training dan punya 27 baris duplikat terhadap `intent_test.csv`. Sumber kebenaran split = `intent_train.csv` (248) + `intent_test.csv` (32).
3. `models/evaluation_report.json` (2026-12-01, metrik 0.9688) adalah salinan lama. Laporan aktif = `reports/evaluation_report.json` (2026-12-06, metrik 1.0000).
4. Satu pertanyaan FAQ gagal (19/20): "transaksi pembayaran otomatis" ter-classify `out_of_scope` sehingga balasan guardrail menggantikan balasan produk. Perlu FAQ/konfigurasi guardrail tambahan bila owner ingin cakupan lebih luas.
5. Skrip training hanya menyimpan model terbaik ke disk; artefak Logistic Regression masih timestamp 2026-11-29 (baseline, bukan refresh).

**Perintah verifikasi ulang (dari `ai-service/`):**
```bash
.venv/bin/python scripts/train_intent_classifier.py        # → reports/evaluation_report.json
.venv/bin/python -m pytest tests/test_rag_eval.py -v -s    # → 2 passed, 19/20 FAQ, 10/10 guardrail
```

---

## 📋 Fase 4 Audit & Fase 5 Integration

For detailed endpoint compliance verification, environment setup, and deployment checklists:  
→ **[PHASE4_AUDIT.md](PHASE4_AUDIT.md)** — Full audit against INTEGRATION_CONTRACT.md, integration gaps, Fase 5 checklist

→ **[docs/intent_classifier_error_analysis.md](docs/intent_classifier_error_analysis.md)** — Analisis kesalahan classifier per-kelas (versi sebelum perbaikan 11 baris training tambahan)

---
