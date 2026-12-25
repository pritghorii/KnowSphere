
from typing import Literal

from pydantic import BaseModel


class DocumentResponse(BaseModel):

    document_id: str

    file_name: str

    file_size: int

    file_hash: str

    chunk_count: int

    status: Literal[
        "processing",
        "indexed",
        "failed",
        "deleting"
    ]

    uploaded_at: str
