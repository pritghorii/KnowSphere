
from datetime import datetime

from src.vector_store import VectorStore

from database.document_repository import DocumentRepository


def migrate():

    vector_store = VectorStore()

    repository = DocumentRepository()

    documents = {}

    try:

        for point in vector_store.get_all_points():

            metadata = point.payload["metadata"]

            document_id = metadata.get("document_id")

            if not document_id:
                continue

            required_fields = {
                "file_name",
                "file_hash",
                "file_size",
                "stored_filename",
                "uploaded_at"
            }

            if not required_fields.issubset(metadata):
                continue

            if document_id not in documents:

                documents[document_id] = {
                    "id": document_id,
                    "file_name": metadata["file_name"],
                    "file_hash": metadata["file_hash"],
                    "file_size": metadata["file_size"],
                    "stored_filename": metadata["stored_filename"],
                    "uploaded_at": datetime.fromisoformat(
                        metadata["uploaded_at"]
                    ),
                    "chunk_count": 0,
                    "status": "indexed"
                }

            documents[document_id]["chunk_count"] += 1

        migrated = 0

        for document in documents.values():

            if repository.get(document["id"]):
                continue

            if repository.get_by_hash(
                document["file_hash"]
            ):

                print(
                    "Duplicate hash skipped:",
                    document["file_name"]
                )

                continue

            repository.create(**document)

            migrated += 1

        print("Migrated documents:", migrated)

    finally:

        vector_store.close()


if __name__ == "__main__":

    migrate()
