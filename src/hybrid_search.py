
from collections import defaultdict

from src.retrieval import RetrievalService
from src.keyword_search import KeywordSearchService


class HybridSearchService:

    def __init__(
        self,
        retrieval_service: RetrievalService,
        keyword_service: KeywordSearchService
    ):

        self.retrieval_service = retrieval_service
        self.keyword_service = keyword_service

    def search(
        self,
        question: str,
        top_k: int = 3,
        candidate_k: int = 10,
        rrf_k: int = 60,
        allowed_document_ids: set[str] | None = None
    ):

        dense_results = self.retrieval_service.retrieve(
            question,
            top_k=candidate_k,
            score_threshold=0.35,
            allowed_document_ids=allowed_document_ids
        )

        sparse_results = self.keyword_service.search(
            question,
            top_k=candidate_k,
            allowed_document_ids=allowed_document_ids
        )

        scores = defaultdict(float)
        payloads = {}

        for rank, result in enumerate(
            dense_results,
            start=1
        ):

            point_id = result.id

            scores[point_id] += 1 / (rrf_k + rank)
            payloads[point_id] = result.payload

        for rank, result in enumerate(
            sparse_results,
            start=1
        ):

            point_id = result["id"]

            scores[point_id] += 1 / (rrf_k + rank)
            payloads[point_id] = result["payload"]

        ranked_ids = sorted(
            scores,
            key=scores.get,
            reverse=True
        )[:top_k]

        return [
            {
                "id": point_id,
                "payload": payloads[point_id],
                "score": scores[point_id]
            }
            for point_id in ranked_ids
        ]
