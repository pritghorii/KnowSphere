
from collections import defaultdict

from src.retrieval import RetrievalService
from src.hybrid_search import HybridSearchService
allowed_document_ids: set[str] | None = None

class HyDESearchService:

    def __init__(
        self,
        retrieval_service: RetrievalService,
        hybrid_service: HybridSearchService
    ):

        self.retrieval_service = retrieval_service
        self.hybrid_service = hybrid_service

    def search(
        self,
        question: str,
        hypothetical_document: str,
        top_k: int = 10,
        candidate_k: int = 10,
        rrf_k: int = 60
    ) -> list[dict]:

        original_results = self.hybrid_service.search(
            question,
            top_k=candidate_k,
            candidate_k=candidate_k,
            allowed_document_ids=allowed_document_ids
        )
        
        hypothetical_results = self.retrieval_service.retrieve(
            hypothetical_document,
            top_k=candidate_k,
            score_threshold=0.35,
            allowed_document_ids=allowed_document_ids
        )
        

        scores = defaultdict(float)

        payloads = {}

        # Original hybrid results
        for rank, result in enumerate(
            original_results, start=1
        ):

            point_id = result["id"]

            scores[point_id] += 1 / (rrf_k + rank)

            payloads[point_id] = result["payload"]

        # HyDE dense retrieval results
        for rank, result in enumerate(
            hyde_results, start=1
        ):

            point_id = result.id

            scores[point_id] += 1 / (rrf_k + rank)

            payloads[point_id] = result.payload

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
