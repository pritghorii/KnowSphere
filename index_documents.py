
from src.ingestion import load_directory
from src.chunking import split_documents
from src.embeddings import EmbeddingService
from src.vector_store import VectorStore


def main():

    documents = load_directory("data")

    chunks = split_documents(
        documents,
        chunk_size=200,
        chunk_overlap=40
    )

    if not chunks:
        print("No documents to index.")
        return

    embedding_service = EmbeddingService()

    embeddings = embedding_service.embed_documents(
        chunks
    )

    vector_store = VectorStore(
        vector_size=embeddings.shape[1]
    )

    try:
        vector_store.add_documents(
            chunks,
            embeddings
        )

        print("Documents:", len(documents))
        print("Chunks:", len(chunks))
        print("Stored vectors:", vector_store.count())

    finally:
        vector_store.close()


if __name__ == "__main__":
    main()
