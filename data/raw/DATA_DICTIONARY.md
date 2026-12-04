# Kamus Data (Data Dictionary) - Meubel Le' Koyo (Tim A26-CS019)

Dokumen ini merupakan referensi resmi struktur dataset, definisi kolom, tipe data, asal pembuatan, serta keterbatasan seluruh berkas data pada repositori `Data-Science-Meubel-Le-Koyo` untuk digunakan oleh Tim Data Science, Tim Gen AI, dan Tim Full-Stack.

---

## 1. Transparansi Sumber Data, Metode Pembuatan, & Keterbatasan

- **Label Status Data:** **Data Sintetis (Simulasi)** — bukan data pembukuan keuangan riil perusahaan.
- **Alasan Penggunaan:** Pencatatan transaksi harian UMKM mitra (Meubel Le' Koyo, Kota Jambi) sebelumnya masih dilakukan secara manual/non-digital serta bersifat privat, sehingga belum tersedia log transaksi terstruktur dalam jumlah memadai untuk analitik dan pelatihan model AI.
- **Metode Pembuatan:** Seluruh dataset dimodelkan berdasarkan hasil observasi langsung ke toko fisik dan wawancara pemilik usaha (Pak Nanang Suryadi), mencakup katalog produk kayu jati dan mahoni Jepara, rentang harga pasar riil, skema pembayaran **Tunai / Transfer Bank** vs cicilan tanpa bunga **Sistem Tabung**, preferensi konstruksi **Knock-Down** untuk pengiriman luar daerah, serta alur tanya-jawab operasional toko. Pada dataset transaksi mentah (`dataset_transaksi_meubel_le_koyo.csv` & `.xlsx`, 318 baris), turut disimulasikan 10 kategori anomali pembukuan yang terdokumentasi di `data/RINCIAN_ANOMALI_DATASET.md`.
- **Keterbatasan Penggunaan:**
  1. Angka volume penjualan, tren bulanan, dan distribusi omzet merepresentasikan skenario simulasi studi kasus, bukan laporan keuangan riil yang diaudit.
  2. Basis pengetahuan FAQ (`20` entri) dan sampel klasifikasi intent (`160` kalimat) merupakan cakupan awal (MVP) sehingga masih dapat diperluas mengikuti variasi pertanyaan pelanggan riil setelah sistem berjalan.
  3. Seluruh model AI maupun model prediksi yang dilatih pada dataset ini berfungsi sebagai *baseline* awal dan perlu dilatih ulang (*retraining*) secara berkala setelah data transaksi dan log percakapan riil terkumpul dari aplikasi web.

---

## 2. Daftar Ringkas Berkas Dataset

| Nama Berkas | Baris | Kolom | Status | Konsumen Utama |
| :--- | :---: | :---: | :--- | :--- |
| `data/dataset_transaksi_meubel_le_koyo.csv` / `.xlsx` | 318 | 18 | Data Mentah (dengan anomali) | Tim Data Science (`notebook.ipynb`) |
| `data/main_data.csv` & `dashboard/main_data.csv` | 300 | 20 | Data Bersih Tervalidasi | Dashboard Streamlit, Tim Full-Stack, Model Prediksi |
| `data/dataset_faq_rag.csv` | 20 | 4 | Data Bersih Siap Pakai | Tim Gen AI (Sistem RAG) |
| `data/dataset_intent_classification.csv` | 160 | 4 | Data Berlabel + Split | Tim Gen AI (Klasifikasi Intent) |

---

## 3. Kamus Data Transaksi Bersih (`data/main_data.csv`)

Hasil *data wrangling* dari dataset mentah dengan total **300 transaksi**, **308 unit**, dan akumulasi omzet **Rp 2.460.600.000**. Seluruh 20 kolom bebas *missing values* dan telah lolos validasi relasional (`total_transaksi == jumlah_unit * harga_satuan`).

> **Catatan untuk Dashboard Streamlit:** Fitur unggah pembaruan data (`Perbarui Dataset`) mewajibkan minimal **12 kolom inti** berikut: `id_transaksi`, `tanggal`, `kategori_produk`, `nama_produk`, `bahan_kayu`, `sistem_konstruksi`, `jumlah_unit`, `harga_satuan`, `total_transaksi`, `metode_pembayaran`, `lokasi_pengiriman`, dan `kanal_penjualan`.

| Nama Kolom | Tipe Data | Nilai Unik | Deskripsi | Rentang / Contoh Nilai |
| :--- | :--- | :---: | :--- | :--- |
| `id_transaksi` | `string` | 300 | Pengenal unik untuk setiap transaksi pesanan. | `TRX-2026-0231`, `TRX-2025-0056` |
| `tanggal` | `date` (`YYYY-MM-DD`) | 231 | Tanggal pencatatan transaksi. | `2025-05-01` s.d. `2026-10-31` |
| `kategori_produk` | `string` (kategorikal) | 9 | Kelompok kategori furnitur di katalog toko. | `Custom / Nempa`, `Kursi Tamu`, `Lemari Pakaian`, `Lemari Hias & Bufet`, `Meja Kerja & Kantor`, `Meja Makan`, `Kursi Teras`, `Kamar Set`, `Bangunan Kayu` |
| `nama_produk` | `string` | 18 | Nama spesifik produk mebel yang dipesan. | `Kursi Tamu Sudut Minimalis Jati`, `Lemari Pakaian 3 Pintu Jati`, `Meja Makan Jati 6 Kursi` |
| `jenis_pesanan` | `string` (kategorikal) | 2 | Klasifikasi tipe pemesanan (stok reguler vs pesanan khusus). | `Standar (Stok Toko)`, `Custom (Nempa)` |
| `bahan_kayu` | `string` (kategorikal) | 2 | Jenis material kayu solid asal Jepara. | `Kayu Jati Jepara`, `Kayu Mahoni Jepara` |
| `dimensi` | `string` | 18 | Spesifikasi ukuran fisik atau formasi set produk. | `160 x 55 x 200 cm`, `240 x 180 cm + Meja Tamu` |
| `sistem_konstruksi` | `string` (kategorikal) | 2 | Metode perakitan struktur furnitur. | `Paten (Lem & Baut)`, `Knock-Down (Bongkar Pasang Baut Penuh)` |
| `penempatan_ruangan` | `string` (kategorikal) | 3 | Kondisi lokasi pemasangan di rumah pelanggan. | `Lantai 1`, `Lantai 2 (Rumah Bertingkat)`, `Ruangan Akses Pintu Sempit` |
| `jumlah_unit` | `integer` | 2 | Kuantitas unit atau set dalam satu pesanan. | `1` s.d. `2` (total 308 unit) |
| `harga_satuan` | `integer` (IDR) | 111 | Harga jual per unit produk dalam Rupiah. | Min `1.300.000`, Median `5.900.000`, Maks `81.000.000` |
| `total_transaksi` | `integer` (IDR) | 111 | Total nilai belanja (`jumlah_unit * harga_satuan`). | Min `1.300.000`, Median `5.900.000`, Maks `81.000.000` |
| `metode_pembayaran` | `string` (kategorikal) | 2 | Skema pembayaran yang dipilih pelanggan. | `Tunai / Transfer Bank` (72,0%), `Sistem Tabung` (28,0%) |
| `status_pesanan` | `string` (kategorikal) | 3 | Status akhir atau progres pemenuhan transaksi. | `Selesai (Lunas)`, `Proses Tabungan (Produksi Dimulai)`, `Barang Dialihkan (Pembeli Tunai Datang)` |
| `lama_produksi_hari` | `integer` | 40 | Durasi pengerjaan/finishing hingga siap kirim (hari). | Min `2`, Median `5`, Rata-rata `10,55`, Maks `59` |
| `lokasi_pengiriman` | `string` (kategorikal) | 2 | Zona pengiriman utama (dalam vs luar kota). | `Kota Jambi` (80,3%), `Luar Kota Jambi` (19,7%) |
| `detail_wilayah` | `string` | 19 | Rincian kecamatan atau kabupaten tujuan pengiriman. | `Kecamatan Jelutung, Kota Jambi`, `Kabupaten Batanghari (Muara Bulian)`, `Wilayah Belum Teridentifikasi` |
| `kanal_penjualan` | `string` (kategorikal) | 3 | Saluran komunikasi tempat pesanan masuk. | `WhatsApp Toko`, `Toko Offline`, `Rekomendasi / Mulut ke Mulut` |
| `bulan_tahun` | `string` (`YYYY-MM`) | 18 | Kolom turunan periode bulanan untuk agregasi tren. | `2025-05` s.d. `2026-10` |
| `customer_tier` | `string` (kategorikal) | 3 | Kolom turunan segmentasi nilai transaksi pelanggan. | `Tier 1: Ekonomis / Satuan (< Rp 4M)`, `Tier 2: Menengah / Set Ruangan (Rp 4M - 12M)`, `Tier 3: Sultan / Custom Premium (> Rp 12M)` |

---

## 4. Kamus Data Basis Pengetahuan RAG (`data/dataset_faq_rag.csv`)

Menyediakan **20 pasangan tanya-jawab terkurasi** mengenai bahan kayu, alur finishing, sistem bongkar pasang (*knock-down*), cicilan Sistem Tabung, pemesanan custom, dan pengiriman untuk digunakan sebagai dokumen *retrieval* chatbot Gen AI.

| Nama Kolom | Tipe Data | Nilai Unik | Deskripsi | Contoh Nilai |
| :--- | :--- | :---: | :--- | :--- |
| `id_faq` | `string` | 20 | Pengenal unik setiap entri FAQ. | `FAQ-01` s.d. `FAQ-20` |
| `topik` | `string` | 20 | Kategori atau judul ringkas topik pertanyaan. | `Bahan Baku & Asal Kayu`, `Alur Finishing & Perakitan`, `Sistem Bongkar Pasang (Knock-down)` |
| `pertanyaan` | `string` | 20 | Kalimat pertanyaan representatif dari calon pembeli. | `Bahan kayu apa yang digunakan oleh Meubel Le' Koyo dan dari mana asalnya?` |
| `jawaban` | `string` | 20 | Penjelasan lengkap sesuai kebijakan operasional Meubel Le' Koyo. | `Meubel Le' Koyo secara eksklusif menggunakan kayu jati dan mahoni asli...` |

**Rekomendasi Penggunaan (RAG):** Gabungkan kolom `topik`, `pertanyaan`, dan `jawaban` menjadi satu dokumen teks per baris sebelum proses *embedding* ke *vector database* (ChromaDB/FAISS) dengan menyimpan `id_faq` dan `topik` sebagai metadata.

---

## 5. Kamus Data Klasifikasi Intent (`data/dataset_intent_classification.csv`)

Menyediakan **160 kalimat berlabel** untuk melatih dan mengevaluasi model klasifikasi maksud (*intent*) pesan pelanggan pada alur chatbot Gen AI.

| Nama Kolom | Tipe Data | Nilai Unik | Deskripsi | Rentang / Contoh Nilai |
| :--- | :--- | :---: | :--- | :--- |
| `id_sample` | `string` | 160 | Pengenal unik setiap sampel kalimat. | `INT-001` s.d. `INT-160` |
| `text` | `string` | 160 | Teks pesan pengguna dalam Bahasa Indonesia. Seluruh 160 kalimat unik (0 duplikasi). | `Berapa uang muka minimal atau DP awal untuk mulai sistem tabung?` |
| `intent` | `string` (kategorikal) | 4 | Label kelas maksud pengguna yang seimbang (40 sampel per kelas). | `tanya_produk` (40), `custom_order` (40), `sistem_tabung` (40), `out_of_scope` (40) |
| `split` | `string` (kategorikal) | 2 | Penanda pembagian data latih (80%) dan data uji (20%). | `train` (128 baris), `test` (32 baris) |

### Definisi Kelas Intent & Aturan Pencegahan Data Leakage

| Label `intent` | Jumlah Total | Alur Penanganan di Chatbot |
| :--- | :---: | :--- |
| `tanya_produk` | 40 | Diarahkan ke pencarian katalog produk / sistem RAG. |
| `custom_order` | 40 | Diarahkan ke panduan pemesanan *Custom / Nempa* dan estimasi spesifikasi. |
| `sistem_tabung` | 40 | Diarahkan ke penjelasan syarat, DP, dan mekanisme cicilan Sistem Tabung. |
| `out_of_scope` | 40 | Ditolak secara sopan karena berada di luar konteks bisnis Meubel Le' Koyo. |

- **Verifikasi Anti-Leakage:** Pemeriksaan normalisasi teks (*lowercase* + *trim*) memastikan terdapat **0 duplikasi** dalam dataset dan **0 irisan kalimat** antara baris `split == "train"` dan `split == "test"`.
- **Catatan Distribusi Split:** Pada kolom `split` bawaan (`128 train` / `32 test`), sebaran data uji adalah `custom_order` (5), `out_of_scope` (8), `sistem_tabung` (9), dan `tanya_produk` (10). Jika tim Gen AI memerlukan evaluasi dengan proporsi kelas uji yang seragam persis (`32 train` / `8 test` per kelas), lakukan pembagian ulang menggunakan `train_test_split(..., test_size=0.2, stratify=df["intent"], random_state=42)` pada seluruh 160 sampel unik sebelum melakukan *vectorization* atau *fitting* model.