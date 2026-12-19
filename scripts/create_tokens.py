"""Generate demo credentials once. Existing credentials are never overwritten."""

import hashlib
import json
import os
import secrets

from app.access_control import DATA_DIR, load_users


def main():
    path = DATA_DIR / "token_hashes.json"
    tokens = {user_id: secrets.token_urlsafe(32) for user_id in load_users()}
    hashes = {
        user_id: hashlib.sha256(token.encode()).hexdigest()
        for user_id, token in tokens.items()
    }
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as stream:
        json.dump(hashes, stream, indent=2)
    for user_id, token in tokens.items():
        print(f"{user_id}: {token}")


if __name__ == "__main__":
    main()
