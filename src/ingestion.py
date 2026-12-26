from pathlib import Path

from langchain_core.documents import Document

from langchain_community.document_loaders import (
    TextLoader,
    PyPDFLoader,
    CSVLoader,
    Docx2txtLoader
)


def load_document(file_path: str) -> list[Document]:

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(file_path)

    extension = path.suffix.lower()

    if extension == ".txt":
        loader = TextLoader(file_path, encoding="utf-8")

    elif extension == ".pdf":
        loader = PyPDFLoader(file_path)

    elif extension == ".csv":
        loader = CSVLoader(file_path)

    elif extension == ".docx":
        loader = Docx2txtLoader(file_path)

    else:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )

    documents = loader.load()

    for doc in documents:
        doc.metadata["file_name"] = path.name
        doc.metadata["file_type"] = extension

    return documents


def load_directory(directory_path: str) -> list[Document]:

    directory = Path(directory_path)

    if not directory.is_dir():
        raise NotADirectoryError(directory_path)

    all_documents = []

    supported_formats = {
        ".txt",
        ".pdf",
        ".csv",
        ".docx"
    }

    for file in sorted(directory.rglob("*")):

        if (
            file.is_file()
            and file.suffix.lower() in supported_formats
        ):
            documents = load_document(str(file))
            all_documents.extend(documents)

    return all_documents