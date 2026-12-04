
# Intent Classifier Error Analysis
## Project Meubel Le' Koyo

### 1. Tujuan

Evaluasi dilakukan untuk mengukur kemampuan Intent Classifier dalam mengelompokkan pertanyaan pengguna ke dalam empat kategori:

- `tanya_produk`
- `sistem_tabung`
- `custom_order`
- `out_of_scope`

Pengujian mencakup evaluasi model, analisis kesalahan prediksi, serta pengujian bahasa informal, typo, singkatan, dan bahasa Jambi.

### 2. Dataset

Dataset yang digunakan:

| Keterangan | Jumlah |
|---|---:|
| Data training awal | 237 |
| Data training setelah perbaikan | 248 |
| Data testing | 32 |
| Jumlah kategori intent | 4 |

Distribusi data testing terdiri dari 8 sampel untuk setiap kategori intent.

Sebanyak 11 sampel tambahan dimasukkan ke data training untuk memperkuat pola pertanyaan yang sebelumnya salah diklasifikasikan.

### 3. Perbandingan Model Sebelum Perbaikan

| Model | Accuracy | F1 Macro | F1 Weighted |
|---|---:|---:|---:|
| Logistic Regression | 81.25% | 81.54% | 81.54% |
| SVM LinearSVC | 90.62% | 90.78% | 90.78% |

Model terbaik adalah SVM LinearSVC dengan character n-gram 2–5.

### 4. Analisis Kesalahan Awal

Ditemukan tiga kesalahan prediksi pada model SVM:

| Query | Expected Intent | Predicted Intent | Confidence |
|---|---|---|---|
| Apakah toko mebel ini menjual pulsa kuota internet Telkomsel? | out_of_scope | tanya_produk | N/A |
| Apakah bahan perabotannya didatangkan langsung dari Jepara? | tanya_produk | sistem_tabung | N/A |
| Berapa lama pengerjaan pintu gebyok jati sampai siap dipasang di lokasi? | custom_order | tanya_produk | N/A |

Catatan: Nilai confidence per sampel tidak tersedia pada laporan evaluasi. Model LinearSVC yang digunakan tidak menyediakan probabilitas prediksi secara langsung.

Penyebab kesalahan yang diidentifikasi:

1. Kata "menjual" dan "toko" membuat pertanyaan non-mebel berpotensi dianggap sebagai pertanyaan produk.
2. Variasi kalimat tentang asal bahan dan lokasi produksi belum cukup terwakili.
3. Model belum konsisten membedakan estimasi pengerjaan pesanan khusus dan informasi produk ready stock.

### 5. Perbaikan Dataset

Ditambahkan 11 sampel training dengan rincian:

| Kategori Intent | Jumlah Data Tambahan |
|---|---:|
| out_of_scope | 5 |
| tanya_produk | 3 |
| custom_order | 3 |
| sistem_tabung | 0 |
| **Total** | **11** |

Penambahan data difokuskan pada pertanyaan non-mebel, asal bahan kayu, dan estimasi pengerjaan pesanan khusus.

Total data training setelah perbaikan menjadi 248 sampel.

### 6. Hasil Evaluasi Setelah Perbaikan

| Model | Accuracy | F1 Macro | F1 Weighted |
|---|---:|---:|---:|
| Logistic Regression | 90.62% | 90.36% | 90.36% |
| SVM LinearSVC | 100% | 100% | 100% |

Model terbaik tetap SVM LinearSVC dengan character n-gram 2–5.

### 7. Confusion Matrix Terbaru

Urutan kelas:

1. tanya_produk
2. sistem_tabung
3. custom_order
4. out_of_scope

| Actual / Predicted | Tanya Produk | Sistem Tabung | Custom Order | Out of Scope |
|---|---:|---:|---:|---:|
| Tanya Produk | 8 | 0 | 0 | 0 |
| Sistem Tabung | 0 | 8 | 0 | 0 |
| Custom Order | 0 | 0 | 8 | 0 |
| Out of Scope | 0 | 0 | 0 | 8 |

Hasil evaluasi:

- Prediksi benar: 32 dari 32 sampel.
- Kesalahan prediksi: 0.
- Accuracy: 100%.

### 8. Pengujian Bahasa Pengguna

Pengujian tambahan dilakukan untuk memastikan model dapat mengenali variasi bahasa pengguna.

| Jenis Pengujian | Hasil |
|---|---:|
| Bahasa Indonesia informal | 5/5 |
| Typo dan singkatan | 7/7 |
| Bahasa Jambi | 8/8 |
| **Total** | **20/20** |

Total hasil pengujian tambahan adalah 20 dari 20 sampel berhasil diklasifikasikan sesuai harapan.

### 9. Pengujian Contact dan Out of Scope

Pengujian tambahan pada API chatbot:

| Jenis Pengujian | Hasil |
|---|---:|
| Pertanyaan kontak WhatsApp | 3/3 |
| Pertanyaan out of scope | 4/4 |

Pertanyaan kontak diarahkan ke kategori `tanya_produk`, sedangkan pertanyaan di luar cakupan layanan Meubel Le' Koyo diarahkan ke `out_of_scope`.

### 10. Kesimpulan

Berdasarkan hasil evaluasi, SVM LinearSVC dengan character n-gram 2–5 memberikan performa terbaik dibandingkan Logistic Regression.

Setelah penambahan 11 sampel training, accuracy dan F1-score SVM meningkat dari 90.62% menjadi 100% pada 32 data testing.

Model juga berhasil melewati pengujian tambahan yang mencakup bahasa informal, typo, singkatan, dan bahasa Jambi.

### 11. Catatan dan Rekomendasi

- Hasil 100% hanya berlaku pada dataset testing yang digunakan dan bukan jaminan performa untuk seluruh pertanyaan pengguna.
- Data testing yang sama digunakan selama proses analisis dan perbaikan dataset. Oleh karena itu, hasil akhir perlu dikonfirmasi menggunakan data testing baru yang belum pernah digunakan.
- Tambahkan variasi pertanyaan nyata dari pengguna secara berkala.
- Pantau kesalahan klasifikasi setelah model diintegrasikan ke chatbot.
- Lakukan evaluasi ulang apabila terdapat perubahan signifikan pada dataset.
