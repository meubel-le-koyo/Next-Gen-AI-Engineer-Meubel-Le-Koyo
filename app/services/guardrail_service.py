import re
from typing import Tuple

class GuardrailService:
    """
    Guardrail and Intent Classification service.
    Detects out-of-scope questions and categorizes user requests into:
    - tanya_produk
    - sistem_tabung
    - custom_order
    - out_of_scope
    """

    # Keyword patterns mapped from dataset_intent_classification.csv
    OUT_OF_SCOPE_PATTERNS = [
        r'\b(politik|presiden|pemilu|menteri|dpr|partai)\b',
        r'\b(sepak\s*bola|skor|pertandingan|liga|mu|liverpool|chelsea)\b',
        r'\b(resep|masak|bumbu|kue|goreng|nasi\s*goreng)\b',
        r'\b(cuaca|hujan|suhu|ramalan)\b',
        r'\b(hp|handphone|android|iphone|layar\s*sentuh|laptop|komputer|coding|python|javascript|java)\b',
        r'\b(pidato|puisi|skripsi|tugas\s*sekolah|pr|matematika|fisika|kuantum|biologi)\b',
        r'\b(catur|game|mobile\s*legends|ff|free\s*fire|pubg)\b',
        r'\b(saham|crypto|bitcoin|investasi\s*bodong|pinjol)\b',
        r'\b(obat|sakit|dokter|penyakit|resep\s*obat)\b'
    ]

    TABUNG_PATTERNS = [
        r'\b(tabung|menabung|sistem\s*tabung|nyicil|cicilan|dp|uang\s*muka|setor|setoran|angsuran)\b',
        r'\b(belum\s*lunas|dialihkan|uang\s*hangus|bunga|denda)\b'
    ]

    CUSTOM_PATTERNS = [
        r'\b(nempa|custom|pesan\s*khusus|pesanan\s*khusus|buatkan|bikin\s*sendiri)\b',
        r'\b(plafon|mentok\s*atap|kitchen\s*set|meja\s*sultan|gebyok|gazebo|pendopo|daun\s*meja|kayu\s*utuh)\b',
        r'\b(ukuran\s*sendiri|desain\s*sendiri|sesuai\s*keinginan)\b'
    ]

    PRODUCT_PATTERNS = [
        r'\b(produk|katalog|kayu\s*jati|mahoni|lemari|kursi|meja|dipan|tempat\s*tidur|tolet|rias)\b',
        r'\b(stok|ready|harga|ongkir|ongkos\s*kirim|antar|pengiriman|jambi|jepara|garansi|finishing)\b',
        r'\b(kamar\s*set|pintu\s*3|pintu\s*4|bongkar\s*pasang|knock\s*down)\b'
    ]

    CONTACT_PATTERNS = [
        r'\b(nomor|no\.?\s|wa\b|whatsapp|wa\s|telepon|telp|hp|contact|kontak|alamat|lokasi|dimana|di\s*mana|alamat\s*kedai|alamat\s*toko)\b',
        r'\b(pak\s*(lik|nanang|suryadi)|pemilik|owner|pengusaha)\b',
        r'\b(jam\s*(buka|tutup|operasional)|buka\s*jam|closing\s*time)\b'
    ]

    GREETING_PATTERNS = [
        r'^(halo|hai|hello|assalamualaikum|salam)[!.? ]*$',
        r'^(selamat\s+(pagi|siang|sore|malam))[!.? ]*$',
        r'^(apa\s+kabar|gimana\s+kabar)[!.? ]*$',
    ]

    def is_hard_out_of_scope(self, text: str) -> bool:
        """
        First-line deterministic guardrail: returns True if text matches explicit out-of-scope regex patterns.
        """
        lower_text = text.lower().strip()
        for pattern in self.OUT_OF_SCOPE_PATTERNS:
            if re.search(pattern, lower_text):
                return True
        return False

    def is_greeting(self, text: str) -> bool:
        """
        Detect greeting/salam pembuka. Return True jika user sekedar sapa.
        """
        lower_text = text.lower().strip()
        for pattern in self.GREETING_PATTERNS:
            if re.search(pattern, lower_text):
                return True
        return False

    def is_contact_question(self, text: str) -> bool:
        """Detect questions about owner contact / store info — these belong in scope, answered by the LLM."""
        lower_text = text.lower().strip()
        return any(re.search(p, lower_text) for p in self.CONTACT_PATTERNS)

    def classify_intent(self, text: str) -> Tuple[str, bool]:
        """
        Classifies intent and determines if query is out of scope.
        Returns: (intent_label, is_out_of_scope)
        """
        lower_text = text.lower().strip()

        # 1. First priority: Check Out-of-Scope Guardrail
        if self.is_hard_out_of_scope(lower_text):
            return "out_of_scope", True

        # 1b. Owner contact / store info questions stay in scope so the LLM can answer them.
        if self.is_contact_question(lower_text):
            return "tanya_produk", False

        # 2. Check Sistem Tabung
        for pattern in self.TABUNG_PATTERNS:
            if re.search(pattern, lower_text):
                return "sistem_tabung", False

        # 3. Check Custom / Nempa
        for pattern in self.CUSTOM_PATTERNS:
            if re.search(pattern, lower_text):
                return "custom_order", False

        # 4. Check Tanya Produk / Layanan
        for pattern in self.PRODUCT_PATTERNS:
            if re.search(pattern, lower_text):
                return "tanya_produk", False

        # ponytail: rule-based baseline; upgrade with Nabilla's fine-tuned model / embeddings
        # If words relate to furniture buying / ordering, default to tanya_produk, else check general relevance
        furniture_context = ["beli", "pesan", "toko", "kayu", "perabot", "meubel", "furnitur", "mebel", "koyo", "nanang"]
        if any(w in lower_text for w in furniture_context):
            return "tanya_produk", False

        # If query has no relevance to furniture or store at all, flag out_of_scope
        return "out_of_scope", True

# Singleton instance
guardrail_service = GuardrailService()
