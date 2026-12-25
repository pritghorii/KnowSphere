
import time

from pathlib import Path

from src.embeddings import EmbeddingService
from src.vector_store import VectorStore
from src.retrieval import RetrievalService
from src.generation import GenerationService
from src.keyword_search import KeywordSearchService
from src.hybrid_search import HybridSearchService
from src.reranker import RerankerService

from src.query_transformer import QueryTransformer
from src.query_generator import QueryGenerator
from src.multi_query_search import MultiQuerySearchService

from src.query_decomposer import QueryDecomposer
from src.decomposition_search import DecompositionSearchService

from src.hyde import HyDEService
from src.hyde_search import HyDESearchService

from src.memory import ConversationMemory
from src.history_rewriter import HistoryRewriter

from src.schemas import Source, RAGResponse


class RAGPipeline:

    VALID_MODES = {
        "normal",
        "deep",
        "decompose",
        "hyde"
    }

    # ==========================================
    # INITIALIZATION
    # ==========================================

    def __init__(self):

        self.embedding_service = EmbeddingService()

        self.vector_store = VectorStore()

        try:

            self.retrieval_service = RetrievalService(
                self.embedding_service,
                self.vector_store
            )

            self.keyword_service = KeywordSearchService(
                self.vector_store.get_all_points()
            )

            self.hybrid_service = HybridSearchService(
                self.retrieval_service,
                self.keyword_service
            )

            self.generation_service = GenerationService()

            self.reranker_service = RerankerService()

            self.query_transformer = QueryTransformer()

            self.multi_query_service = MultiQuerySearchService(
                self.hybrid_service
            )

            self.decomposition_service = DecompositionSearchService(
                self.hybrid_service,
                self.reranker_service
            )

            self.hyde_search_service = HyDESearchService(
                self.retrieval_service,
                self.hybrid_service
            )

            # Lazy initialization

            self.query_generator = None

            self.query_decomposer = None

            self.hyde_service = None

            self.history_rewriter = None

        except Exception:

            self.vector_store.close()

            raise

    # ==========================================
    # CONVERSATION-AWARE QUERY REWRITING
    # ==========================================

    def _rewrite_question(
        self,
        question: str,
        memory: ConversationMemory | None,
        force_rewrite: bool = False
    ) -> str:

        if memory is None or memory.is_empty():
            return question

        if (
            not force_rewrite
            and not HistoryRewriter.needs_rewriting(question)
        ):
            return question

        if self.history_rewriter is None:

            self.history_rewriter = HistoryRewriter()

        return self.history_rewriter.rewrite(
            question,
            memory,
            force=force_rewrite
        )



    def _retrieve(
        self,
        question: str,
        transformed_query: str,
        mode: str,
        allowed_document_ids: set[str] | None = None
    ) -> tuple[list[dict], list[str]]:

        search_queries = [transformed_query]

        if allowed_document_ids is not None and not allowed_document_ids:
            return [], search_queries

        if mode == "deep":

            if self.query_generator is None:
                self.query_generator = QueryGenerator()

            search_queries = self.query_generator.generate_queries(
                question
            )

            if transformed_query not in search_queries:
                search_queries.append(transformed_query)

            candidates = self.multi_query_service.search(
                search_queries,
                top_k=10,
                candidate_k=10,
                allowed_document_ids=allowed_document_ids
            )

        elif mode == "decompose":

            if self.query_decomposer is None:
                self.query_decomposer = QueryDecomposer()

            search_queries = self.query_decomposer.decompose(
                question
            )

            results = self.decomposition_service.search(
                search_queries,
                candidate_k=10,
                per_question_k=2,
                allowed_document_ids=allowed_document_ids
            )

            return results, search_queries

        elif mode == "hyde":

            if self.hyde_service is None:
                self.hyde_service = HyDEService()

            hypothetical_document = self.hyde_service.generate_document(
                question
            )

            candidates = self.hyde_search_service.search(
                transformed_query,
                hypothetical_document,
                top_k=10,
                candidate_k=10,
                allowed_document_ids=allowed_document_ids
            )

        else:

            candidates = self.hybrid_service.search(
                transformed_query,
                top_k=10,
                candidate_k=10,
                allowed_document_ids=allowed_document_ids
            )

        results = self.reranker_service.rerank(
            question,
            candidates,
            top_k=3
        )

        return results, search_queries

    
    def _build_sources(
        self,
        results: list[dict]
    ) -> list[Source]:

        sources = []

        for index, result in enumerate(
            results,
            start=1
        ):

            payload = result["payload"]

            metadata = payload["metadata"]

            file_name = metadata.get("file_name")

            if not file_name:

                file_name = Path(
                    metadata.get("source", "unknown")
                ).name

            source = Source(
                reference=index,
                file_name=file_name,
                content=payload["text"],
                retrieval_score=result["score"],
                rerank_score=result.get("rerank_score"),
                matched_questions=result.get(
                    "matched_questions",
                    []
                )
            )

            sources.append(source)

        return sources

    def ask(
        self,
        question: str,
        mode: str = "normal",
        memory: ConversationMemory | None = None,
        force_rewrite: bool = False,
        allowed_document_ids: set[str] | None = None
    ) -> RAGResponse:

        question = question.strip()

        if not question:

            raise ValueError(
                "Question cannot be empty."
            )

        if mode not in self.VALID_MODES:

            raise ValueError(
                f"Invalid mode: {mode}"
            )

        start = time.perf_counter()

        standalone_question = self._rewrite_question(
            question,
            memory,
            force_rewrite
        )

        transformed_query = self.query_transformer.transform(
            standalone_question
        )

        results, search_queries = self._retrieve(
            standalone_question,
            transformed_query,
            mode,
            allowed_document_ids=allowed_document_ids
        )

        if not results:

            answer = "No relevant information found."

        else:

            context = self.retrieval_service.build_context(
                results
            )

            answer = self.generation_service.generate(
                standalone_question,
                context
            )

        sources = self._build_sources(results)

        if memory is not None:

            memory.add_turn(
                question,
                answer
            )

        return RAGResponse(
            question=question,
            standalone_question=standalone_question,
            transformed_query=transformed_query,
            answer=answer,
            mode=mode,
            sources=sources,
            search_queries=search_queries,
            latency=round(
                time.perf_counter() - start,
                3
            )
        )


    def stream_ask(
        self,
        question: str,
        mode: str = "normal",
        memory: ConversationMemory | None = None,
        force_rewrite: bool = False,
        allowed_document_ids: set[str] | None = None
    ):

        question = question.strip()

        if not question:

            raise ValueError(
                "Question cannot be empty."
            )

        if mode not in self.VALID_MODES:

            raise ValueError(
                f"Invalid mode: {mode}"
            )

        start = time.perf_counter()

   

        standalone_question = self._rewrite_question(
            question,
            memory,
            force_rewrite
        )


        transformed_query = self.query_transformer.transform(
            standalone_question
        )

    

        results, search_queries = self._retrieve(
            standalone_question,
            transformed_query,
            mode,
            allowed_document_ids=allowed_document_ids
        )

        # STEP 4: Build sources

        sources = self._build_sources(results)

   

        yield {
            "event": "metadata",
            "data": {
                "question": question,
                "standalone_question": standalone_question,
                "transformed_query": transformed_query,
                "mode": mode,
                "search_queries": search_queries,
                "sources": [
                    source.model_dump()
                    for source in sources
                ]
            }
        }

        answer_parts = []

        first_token_time = None

        # STEP 6: Stream answer

        if not results:

            answer = "No relevant information found."

            answer_parts.append(answer)

            first_token_time = (
                time.perf_counter() - start
            )

            yield {
                "event": "token",
                "data": {
                    "text": answer
                }
            }

        else:

            context = self.retrieval_service.build_context(
                results
            )

            for chunk in self.generation_service.stream_generate(
                standalone_question,
                context
            ):

                if first_token_time is None:

                    first_token_time = (
                        time.perf_counter() - start
                    )

                answer_parts.append(chunk)

                yield {
                    "event": "token",
                    "data": {
                        "text": chunk
                    }
                }


        answer = "".join(answer_parts)


        if memory is not None:

            memory.add_turn(
                question,
                answer
            )


        yield {
            "event": "done",
            "data": {
                "latency": round(
                    time.perf_counter() - start,
                    3
                ),
                "time_to_first_token": (
                    round(first_token_time, 3)
                    if first_token_time is not None
                    else None
                )
            }
        }

 
    def refresh_keyword_index(self):

        points = self.vector_store.get_all_points()

        self.keyword_service.rebuild(points)


    def close(self):

        self.vector_store.close()
