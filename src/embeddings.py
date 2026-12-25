
import numpy as np

from sentence_transformers import SentenceTransformer
from langchain_core.documents import Document


class EmbeddingService:

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    ):

        self.model = SentenceTransformer(model_name)

    def embed_text(self, text: str) -> np.ndarray:

        return self.model.encode(
            text,
            normalize_embeddings=True
        )

    def embed_documents(
        self,
        documents: list[Document]
    ) -> np.ndarray:

        texts = [
            doc.page_content
            for doc in documents
        ]

        return self.model.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=True
        )
