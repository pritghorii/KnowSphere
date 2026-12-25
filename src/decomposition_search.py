
from src.hybrid_search import HybridSearchService
from src.reranker import RerankerService
allowed_document_ids: set[str] | None = None

class DecompositionSearchService:

    def __init__(
        self,
        hybrid_service: HybridSearchService,
        reranker_service: RerankerService
    ):

        self.hybrid_service = hybrid_service
        self.reranker_service = reranker_service

    def search(
        self,
        sub_questions: list[str],
        candidate_k: int = 10,
        per_question_k: int = 2
    ) -> list[dict]:

        documents = {}

        for question in sub_questions:

            candidates = self.hybrid_service.search(
                sub_question,
                top_k=candidate_k,
                candidate_k=candidate_k,
                allowed_document_ids=allowed_document_ids
)

            if not candidates:
                continue

            results = self.reranker_service.rerank(
                question,
                candidates,
                top_k=per_question_k
            )

            for result in results:

                point_id = result["id"]

                if point_id not in documents:

                    documents[point_id] = {
                        **result,
                        "matched_questions": [question]
                    }

                else:

                    documents[point_id][
                        "matched_questions"
                    ].append(question)

        return list(documents.values())
