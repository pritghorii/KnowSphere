
from sentence_transformers import CrossEncoder


class RerankerService:

    def __init__(
        self,
        model_name: str = (
            "cross-encoder/ms-marco-MiniLM-L6-v2"
        )
    ):

        self.model = CrossEncoder(model_name)

    def rerank(
        self,
        question: str,
        results: list[dict],
        top_k: int = 3
    ) -> list[dict]:

        if not results:
            return []

        pairs = [
            (
                question,
                result["payload"]["text"]
            )
            for result in results
        ]

        scores = self.model.predict(
            pairs,
            batch_size=16,
            show_progress_bar=False
        )

        reranked_results = []

        for result, score in zip(results, scores):

            reranked_results.append({
                **result,
                "rerank_score": float(score)
            })

        reranked_results.sort(
            key=lambda result: result["rerank_score"],
            reverse=True
        )

        return reranked_results[:top_k]
