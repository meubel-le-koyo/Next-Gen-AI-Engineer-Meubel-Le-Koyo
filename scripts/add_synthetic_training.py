import csv
from pathlib import Path

path = Path(__file__).parent.parent / "data/raw/dataset_intent_classification.csv"
rows = [
    ["SYN-001", "Apakah toko punya meja pelayanan untuk usaha kecil?", "tanya_produk", "train"],
    ["SYN-002", "Kursi santai untuk teras tersedia untuk pembelian sekarang?", "tanya_produk", "train"],
    ["SYN-003", "Tolong buatkan rak pajangan memakai kayu jati pilihan untuk galeri saya.", "custom_order", "train"],
    ["SYN-004", "Pesanan bufet dengan material grade unggulan bisa dikerjakan?", "custom_order", "train"],
    ["SYN-005", "Pembuatan pintu ukiran sesuai rancangan pelanggan butuh berapa hari?", "custom_order", "train"],
    ["SYN-006", "Kapan proyek lemari built-in yang dipesan selesai dikerjakan?", "custom_order", "train"],
    ["SYN-007", "Apakah tempat ini menerima pengajuan kredit dengan agunan sertifikat?", "out_of_scope", "train"],
    ["SYN-008", "Toko ini menyediakan layanan pencairan uang dengan jaminan aset?", "out_of_scope", "train"],
    ["SYN-009", "Saya mau mengambil satu bangku dari paket yang sedang dijual.", "tanya_produk", "train"],
    ["SYN-010", "Apakah satu unit rak bisa dibeli tanpa mengambil seluruh set?", "tanya_produk", "train"],
]
with path.open(newline="", encoding="utf-8") as f:
    existing = list(csv.DictReader(f))
ids = {r["id_sample"] for r in existing}
assert not ids.intersection({r[0] for r in rows})
existing.extend(dict(zip(["id_sample", "text", "intent", "split"], r)) for r in rows)
with path.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["id_sample", "text", "intent", "split"])
    writer.writeheader()
    writer.writerows(existing)
print(f"wrote {len(rows)} synthetic train rows; total {len(existing)}")
