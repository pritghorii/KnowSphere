from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

from backend.src.database.models.base import Base

_MODELS_DIR = Path(__file__).resolve().parent


def _load_module(name: str, relative_path: str) -> Any:
    path = _MODELS_DIR / relative_path
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load model module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


_user_mod = _load_module("backend.src.database.models.auth.user_models", "auth/user.models.py")
_auth_mod = _load_module("backend.src.database.models.auth.auth_model", "auth/auth.model.py")
_chathistory_mod = _load_module(
    "backend.src.database.models.chat.chathistory_model", "chat/chathistory.model.py"
)
_chatmessage_mod = _load_module(
    "backend.src.database.models.chat.chatmessage_model", "chat/chatmessage.model.py"
)
_document_mod = _load_module(
    "backend.src.database.models.document.document_model", "document/document.model.py"
)

User = _user_mod.User
AuthSession = _auth_mod.AuthSession
RefreshToken = _auth_mod.RefreshToken
ChatSession = _chathistory_mod.ChatSession
ChatMessage = _chatmessage_mod.ChatMessage
DocumentRecord = _document_mod.DocumentRecord

__all__ = [
    "AuthSession",
    "Base",
    "ChatMessage",
    "ChatSession",
    "DocumentRecord",
    "RefreshToken",
    "User",
]
