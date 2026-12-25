
import hashlib
import uuid

from pathlib import Path
from sqlalchemy.exc import IntegrityError

from src.ingestion import load_document
from src.chunking import split_documents
from src.pipeline import RAGPipeline

from database.document_repository import DocumentRepository


class DuplicateDocumentError(Exception):
    pass


class DocumentManager:

    SUPPORTED_FORMATS = {
        ".txt",
        ".pdf",
        ".csv",
        ".docx"
    }

    MAX_FILE_SIZE = 10 * 1024 * 1024

    def __init__(self, pipeline: RAGPipeline):

        self.pipeline = pipeline
        self.repository = DocumentRepository()
        self.upload_directory = Path("uploads")

        self.upload_directory.mkdir(
            parents=True,
            exist_ok=True
        )

    @staticmethod
    def calculate_hash(content: bytes) -> str:

        return hashlib.sha256(content).hexdigest()

    @staticmethod
    def serialize(document):

        return {
            "document_id": document.id,
            "file_name": document.file_name,
            "file_size": document.file_size,
            "file_hash": document.file_hash,
            "chunk_count": document.chunk_count,
            "status": document.status,
            "uploaded_at": document.uploaded_at.isoformat()
        }

    def find_duplicate(
        self,
        file_hash: str,
        user_id: str
    ):

        document = self.repository.get_by_hash(
            file_hash,
            user_id
        )

        return document.id if document else None

    def upload_document(
        self,
        filename: str,
        content: bytes,
        user_id: str
    ) -> dict:

        filename = Path(filename).name
        extension = Path(filename).suffix.lower()

        if extension not in self.SUPPORTED_FORMATS:
            raise ValueError("Unsupported file format.")

        if len(filename) > 255:
            raise ValueError("Filename is too long.")

        if not content:
            raise ValueError("File cannot be empty.")

        if len(content) > self.MAX_FILE_SIZE:
            raise ValueError("Maximum file size is 10 MB.")

        file_hash = self.calculate_hash(content)

        if self.find_duplicate(file_hash, user_id):
            raise DuplicateDocumentError(
                "This document is already registered."
            )

        document_id = str(uuid.uuid4())
        stored_filename = f"{document_id}{extension}"
        file_path = self.upload_directory / stored_filename

        try:

            self.repository.create(
                user_id=user_id,
                id=document_id,
                file_name=filename,
                stored_filename=stored_filename,
                file_hash=file_hash,
                file_size=len(content),
                chunk_count=0,
                status="processing"
            )

        except IntegrityError:

            if self.find_duplicate(file_hash, user_id):
                raise DuplicateDocumentError(
                    "This document is already registered."
                )

            raise

        try:

            file_path.write_bytes(content)

            documents = load_document(str(file_path))

            for document in documents:

                document.metadata.update({
                    "document_id": document_id,
                    "user_id": user_id,
                    "file_name": filename,
                    "source": filename
                })

            chunks = split_documents(
                documents,
                chunk_size=200,
                chunk_overlap=40
            )

            chunks = [
                chunk
                for chunk in chunks
                if chunk.page_content.strip()
            ]

            if not chunks:
                raise ValueError("No readable text found.")

            embeddings = (
                self.pipeline.embedding_service
                .embed_documents(chunks)
            )

            self.pipeline.vector_store.add_documents(
                chunks,
                embeddings
            )

            self.pipeline.refresh_keyword_index()

            record = self.repository.update(
                document_id,
                user_id,
                chunk_count=len(chunks),
                status="indexed"
            )

            return self.serialize(record)

        except Exception:

            self.repository.update(
                document_id,
                user_id,
                status="failed"
            )

            self.pipeline.vector_store.delete_document(
                document_id
            )

            file_path.unlink(missing_ok=True)

            self.pipeline.refresh_keyword_index()

            raise

    def list_documents(self, user_id: str) -> list[dict]:

        return [
            self.serialize(document)
            for document in self.repository.list_all(user_id)
        ]

    def delete_document(
        self,
        document_id: str,
        user_id: str
    ) -> bool:

        document = self.repository.get(
            document_id,
            user_id
        )

        if document is None:
            return False

        self.repository.update(
            document_id,
            user_id,
            status="deleting"
        )

        self.pipeline.vector_store.delete_document(
            document_id
        )

        self.pipeline.refresh_keyword_index()

        file_path = (
            self.upload_directory
            / document.stored_filename
        )

        file_path.unlink(missing_ok=True)

        self.repository.delete(
            document_id,
            user_id
        )

        return True
