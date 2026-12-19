"""Resolve bearer tokens to synthetic users from the local credential file."""

import hashlib
import json
import secrets
from typing import Optional

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.access_control import DATA_DIR, load_users

bearer = HTTPBearer(auto_error=False)


def get_current_user_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
):
    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or missing token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized

    digest = hashlib.sha256(credentials.credentials.encode()).hexdigest()
    try:
        hashes = json.loads((DATA_DIR / "token_hashes.json").read_text(encoding="utf-8"))
        users = load_users()
        if not isinstance(hashes, dict) or not all(
            isinstance(value, str) and value.isascii() for value in hashes.values()
        ):
            raise ValueError("Invalid token file")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=503, detail="Authentication unavailable") from exc

    for user_id, stored_digest in hashes.items():
        if secrets.compare_digest(digest, stored_digest) and user_id in users:
            return user_id
    raise unauthorized
