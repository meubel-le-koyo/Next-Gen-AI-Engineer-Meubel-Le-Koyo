import os
import csv
import chromadb
from chromadb.config import Settings as ChromaSettings
from typing import List, Dict, Any, Optional
from app.config import get_settings

settings = get_settings()

class VectorStoreService:
    """
    ChromaDB Vector Store wrapper for indexing and retrieval.
    Includes fallback embeddings to allow zero-config offline tests.
    """
    def __init__(self):
        os.makedirs(settings.chroma_persist_dir, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        self.collection_name = settings.collection_name
        self._collection = None

    def get_collection(self):
        if self._collection is None:
            # ponytail: default ChromaDB embedding; upgrade to Google text-embedding-004 when API key active
            self._collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "Knowledge Base FAQ Meubel Le' Koyo"}
            )
        return self._collection

    def ingest_faq_csv(self, csv_file_path: str, force_reindex: bool = False) -> int:
        """
        Reads FAQ CSV and indexes documents into ChromaDB.
        Returns total number of documents indexed.
        """
        if not os.path.exists(csv_file_path):
            raise FileNotFoundError(f"File dataset tidak ditemukan: {csv_file_path}")

        if force_reindex:
            try:
                self.client.delete_collection(name=self.collection_name)
            except Exception:
                pass
            self._collection = None

        collection = self.get_collection()

        documents: List[str] = []
        metadatas: List[Dict[str, Any]] = []
        ids: List[str] = []

        with open(csv_file_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                id_faq = row.get("id_faq", "").strip()
                topik = row.get("topik", "").strip()
                pertanyaan = row.get("pertanyaan", "").strip()
                jawaban = row.get("jawaban", "").strip()

                if not id_faq or not jawaban:
                    continue

                # Document text rich with semantic signals
                doc_text = f"Topik: {topik}\nPertanyaan: {pertanyaan}\nJawaban: {jawaban}"

                documents.append(doc_text)
                metadatas.append({
                    "id_faq": id_faq,
                    "topik": topik,
                    "pertanyaan": pertanyaan,
                    "jawaban": jawaban
                })
                ids.append(id_faq)

        if documents:
            collection.upsert(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )

        return len(documents)

    def search(self, query: str, top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Retrieves top_k relevant FAQ chunks for given query.
        """
        k = top_k or settings.similarity_top_k
        collection = self.get_collection()

        # If collection is empty, return empty list
        if collection.count() == 0:
            return []

        results = collection.query(
            query_texts=[query],
            n_results=min(k, collection.count())
        )

        matched: List[Dict[str, Any]] = []
        if not results or not results.get("documents"):
            return matched

        docs = results["documents"][0]
        metas = results["metadatas"][0] if results.get("metadatas") else []
        distances = results["distances"][0] if results.get("distances") else []
        ids = results["ids"][0] if results.get("ids") else []

        for i in range(len(docs)):
            dist = distances[i] if i < len(distances) else 1.0
            # Chroma L2/cosine distance conversion to normalized score [0, 1]
            score = max(0.0, 1.0 - (dist / 2.0))
            meta = metas[i] if i < len(metas) else {}

            matched.append({
                "id_faq": ids[i] if i < len(ids) else f"DOC-{i}",
                "topik": meta.get("topik", "Umum"),
                "pertanyaan": meta.get("pertanyaan", ""),
                "jawaban": meta.get("jawaban", ""),
                "text": docs[i],
                "score": round(score, 3)
            })

        return matched

    def count(self) -> int:
        return self.get_collection().count()

# Singleton instance
vector_store = VectorStoreService()
