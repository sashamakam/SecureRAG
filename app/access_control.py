"""The same policy is applied by Qdrant and checked again before generation."""

import json

from qdrant_client import models

from app.ingestion import DATA_DIR


def load_users():
    users = json.loads((DATA_DIR / "users.json").read_text(encoding="utf-8"))
    profiles = {user["user_id"]: user for user in users}
    if len(profiles) != len(users):
        raise ValueError("Duplicate user ID")
    return profiles


def get_user(user_id):
    try:
        return load_users()[user_id]
    except KeyError as exc:
        raise ValueError("Unknown user") from exc


def is_authorized(user, payload):
    return (
        user["tenant_id"] == payload["tenant_id"]
        and user["clearance"] >= payload["classification_level"]
        and (
            user["role"] in payload["allowed_roles"]
            or user["user_id"] in payload["allowed_users"]
        )
    )


def _equals(field, value):
    return models.FieldCondition(key=field, match=models.MatchValue(value=value))


def build_access_filter(user):
    """Require tenant AND clearance AND (role OR explicit user grant)."""
    return models.Filter(
        must=[
            _equals("tenant_id", user["tenant_id"]),
            models.FieldCondition(
                key="classification_level",
                range=models.Range(lte=user["clearance"]),
            ),
            models.Filter(
                should=[
                    _equals("allowed_roles", user["role"]),
                    _equals("allowed_users", user["user_id"]),
                ]
            ),
        ]
    )
