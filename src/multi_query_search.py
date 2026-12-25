
from collections import defaultdict

from src.hybrid_search import HybridSearchService
allowed_document_ids: set[str] | None = None

class MultiQuerySearchService:

    def __init__(
        self,
        hybrid_service: HybridSearchService
    ):

        self.hybrid_service = hybrid_service

    def search(
        self,
        queries: list[str],
        top_k: int = 10,
        candidate_k: int = 10,
        rrf_k: int = 60
    ) -> list[dict]:

        scores = defaultdict(float)

        documents = {}

        unique_queries = list(dict.fromkeys(queries))

        for query in unique_queries:

            results = self.hybrid_service.search(
                query,
                top_k=candidate_k,
                candidate_k=candidate_k,
                allowed_document_ids=allowed_document_ids
)

            for rank, result in enumerate(
                results, start=1
            ):

                point_id = result["id"]

                scores[point_id] += (
                    1 / (rrf_k + rank)
                )

                documents[point_id] = result

        ranked_ids = sorted(
            scores,
            key=scores.get,
            reverse=True
        )[:top_k]

        final_results = []

        for point_id in ranked_ids:

            final_results.append({
                **documents[point_id],
                "score": scores[point_id]
            })

        return final_results
