
import re
import numpy as np

from rank_bm25 import BM25Okapi


class KeywordSearchService:

    def __init__(self, points):
        self.rebuild(points)

    @staticmethod
    def tokenize(text: str) -> list[str]:

        return re.findall(r"\w+", text.lower())

    def rebuild(self, points):

        self.points = list(points)
        self.bm25 = self.build_index(self.points)

    def build_index(self, points):

        if not points:
            return None

        tokenized = [
            self.tokenize(point.payload["text"])
            for point in points
        ]

        if not any(tokenized):
            return None

        return BM25Okapi(tokenized)

    def search(
        self,
        query: str,
        top_k: int = 5,
        allowed_document_ids: set[str] | None = None
    ):

        if allowed_document_ids is None:

            points = self.points
            bm25 = self.bm25

        else:

            points = [
                point
                for point in self.points
                if point.payload["metadata"].get(
                    "document_id"
                ) in allowed_document_ids
            ]

            bm25 = self.build_index(points)

        if bm25 is None:
            return []

        tokens = self.tokenize(query)

        if not tokens:
            return []

        scores = bm25.get_scores(tokens)

        indices = np.argsort(scores)[::-1]

        results = []

        for index in indices:

            document_tokens = self.tokenize(
                points[index].payload["text"]
            )

            if not set(tokens).intersection(document_tokens):
                continue

            results.append({
                "id": points[index].id,
                "payload": points[index].payload,
                "score": float(scores[index])
            })

            if len(results) >= top_k:
                break

        return results
