
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    UploadFile,
    File
)

from backend.src.auth.dependencies import get_current_user

from backend.src.database.models.models import User

from backend.src.api.document_schemas import DocumentResponse

from src.document_manager import (
    DocumentManager,
    DuplicateDocumentError
)


router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"]
)


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=201
)
def upload_document(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):

    manager = request.app.state.document_manager

    try:

        content = file.file.read(
            DocumentManager.MAX_FILE_SIZE + 1
        )

    finally:

        file.file.close()

    if len(content) > DocumentManager.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Maximum file size is 10 MB."
        )

    with request.app.state.request_lock:

        try:

            return manager.upload_document(
                filename=file.filename or "",
                content=content,
                user_id=current_user.id
            )

        except DuplicateDocumentError as error:

            raise HTTPException(
                status_code=409,
                detail=str(error)
            )

        except ValueError as error:

            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        except Exception:

            raise HTTPException(
                status_code=500,
                detail="Unable to index document."
            )


@router.get(
    "",
    response_model=list[DocumentResponse]
)
def list_documents(
    request: Request,
    current_user: User = Depends(get_current_user)
):

    manager = request.app.state.document_manager

    with request.app.state.request_lock:

        return manager.list_documents(
            current_user.id
        )


@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    request: Request,
    current_user: User = Depends(get_current_user)
):

    manager = request.app.state.document_manager

    with request.app.state.request_lock:

        deleted = manager.delete_document(
            document_id,
            current_user.id
        )

    if not deleted:

        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return {
        "message": "Document deleted.",
        "document_id": document_id
    }
