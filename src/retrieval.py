from src.embeddings import EmbeddingService
from src.vector_store import VectorStore


class RetrievalService:

    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_store: VectorStore
    ):
        self.embedding_service = embedding_service
        self.vector_store = vector_store

    def retrieve(
        self,
        question: str,
        top_k: int = 3,
        score_threshold: float = 0.20,
        allowed_document_ids: set[str] | None = None
    ):
        query_embedding = self.embedding_service.embed_text(
            question
        )

        return self.vector_store.search(
            query_embedding,
            top_k=top_k,
            score_threshold=score_threshold,
            allowed_document_ids=allowed_document_ids
        )

    def build_context(self, results) -> str:

        context_parts = []

        for index, result in enumerate(results, start=1):

            payload = (
                result["payload"]
                if isinstance(result, dict)
                else result.payload
            )

            text = payload["text"]
            source = payload["metadata"]["source"]

            context_parts.append(
                f"Reference [{index}]\n"
                f"Source: {source}\n"
                f"Content: {text}"
            )

        return "\n\n".join(context_parts)