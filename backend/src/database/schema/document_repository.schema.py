
from sqlalchemy import select

from backend.database.connection import SessionLocal
from backend.src.database.models.models import DocumentRecord


class DocumentRepository:

    def create(self, user_id: str, **data):

        with SessionLocal.begin() as db:

            document = DocumentRecord(
                user_id=user_id,
                **data
            )

            db.add(document)
            db.flush()
            db.refresh(document)

            return document

    def get(self, document_id: str, user_id: str):

        with SessionLocal() as db:

            statement = select(DocumentRecord).where(
                DocumentRecord.id == document_id,
                DocumentRecord.user_id == user_id
            )

            return db.scalar(statement)

    def get_by_hash(self, file_hash: str, user_id: str):

        with SessionLocal() as db:

            statement = select(DocumentRecord).where(
                DocumentRecord.file_hash == file_hash,
                DocumentRecord.user_id == user_id
            )

            return db.scalar(statement)

    def list_all(self, user_id: str):

        with SessionLocal() as db:

            statement = (
                select(DocumentRecord)
                .where(DocumentRecord.user_id == user_id)
                .order_by(DocumentRecord.uploaded_at.desc())
            )

            return list(db.scalars(statement).all())

    def indexed_ids(self, user_id: str) -> set[str]:

        with SessionLocal() as db:

            statement = select(DocumentRecord.id).where(
                DocumentRecord.user_id == user_id,
                DocumentRecord.status == "indexed"
            )

            return set(db.scalars(statement).all())

    def update(
        self,
        document_id: str,
        user_id: str,
        **data
    ):

        allowed_fields = {"status", "chunk_count"}

        if not set(data).issubset(allowed_fields):
            raise ValueError("Invalid update fields.")

        with SessionLocal.begin() as db:

            statement = select(DocumentRecord).where(
                DocumentRecord.id == document_id,
                DocumentRecord.user_id == user_id
            )

            document = db.scalar(statement)

            if document is None:
                return None

            for key, value in data.items():
                setattr(document, key, value)

            db.flush()

            return document

    def delete(self, document_id: str, user_id: str):

        with SessionLocal.begin() as db:

            statement = select(DocumentRecord).where(
                DocumentRecord.id == document_id,
                DocumentRecord.user_id == user_id
            )

            document = db.scalar(statement)

            if document is None:
                return False

            db.delete(document)

        return True
