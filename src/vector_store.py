
import uuid
import numpy as np

from qdrant_client import QdrantClient

from qdrant_client.models import (
    VectorParams,
    Distance,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    MatchAny,
    FilterSelector
)

from langchain_core.documents import Document


class VectorStore:

    def __init__(
        self,
        collection_name: str = "knowsphere",
        vector_size: int = 384
    ):

        self.client = QdrantClient(
            path="qdrant_data",
            force_disable_check_same_thread=True
        )

        self.collection_name = collection_name

        if not self.client.collection_exists(collection_name):

            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=Distance.COSINE
                )
            )

    def add_documents(
        self,
        documents: list[Document],
        embeddings: np.ndarray
    ):

        if len(documents) != len(embeddings):

            raise ValueError(
                "Documents and embeddings count mismatch."
            )

        points = []

        for document, embedding in zip(
            documents,
            embeddings
        ):

            point = PointStruct(
                id=str(uuid.uuid4()),
                vector=embedding.tolist(),
                payload={
                    "text": document.page_content,
                    "metadata": document.metadata
                }
            )

            points.append(point)

        if points:

            self.client.upsert(
                collection_name=self.collection_name,
                points=points,
                wait=True
            )

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 3,
        score_threshold: float = 0.35,
        allowed_document_ids: set[str] | None = None
    ):

        if allowed_document_ids is not None and not allowed_document_ids:
            return []

        query_filter = None

        if allowed_document_ids is not None:

            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="metadata.document_id",
                        match=MatchAny(
                            any=list(allowed_document_ids)
                        )
                    )
                ]
            )

        results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_embedding.tolist(),
            query_filter=query_filter,
            limit=top_k,
            score_threshold=score_threshold,
            with_payload=True
        )

        return results.points

    def get_all_points(self):

        all_points = []

        offset = None

        while True:

            points, offset = self.client.scroll(
                collection_name=self.collection_name,
                limit=100,
                offset=offset,
                with_payload=True,
                with_vectors=False
            )

            all_points.extend(points)

            if offset is None:
                break

        return all_points

    def delete_document(self, document_id: str):

        document_filter = Filter(
            must=[
                FieldCondition(
                    key="metadata.document_id",
                    match=MatchValue(
                        value=document_id
                    )
                )
            ]
        )

        self.client.delete(
            collection_name=self.collection_name,
            points_selector=FilterSelector(
                filter=document_filter
            ),
            wait=True
        )

    def count(self) -> int:

        return self.client.count(
            collection_name=self.collection_name,
            exact=True
        ).count

    def close(self):

        self.client.close()
