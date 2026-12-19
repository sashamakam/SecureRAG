"""Read and validate the synthetic company documents before indexing."""

import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def load_documents():
    return json.loads((DATA_DIR / "documents.json").read_text(encoding="utf-8"))


def validate_document(document):
    for field in ("document_id", "tenant_id", "title", "text"):
        value = document.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Missing or empty field: {field}")

    level = document.get("classification_level")
    if type(level) is not int or level not in (1, 2, 3):
        raise ValueError("Invalid classification level")

    for field in ("allowed_roles", "allowed_users"):
        entries = document.get(field)
        if not isinstance(entries, list) or not all(
            isinstance(entry, str) and entry.strip() for entry in entries
        ):
            raise ValueError(f"Invalid access list: {field}")


def preprocess_document(document):
    return {**document, "text": document["text"].strip()}


def ingest_documents():
    processed = []
    ids = set()
    for document in load_documents():
        validate_document(document)
        if document["document_id"] in ids:
            raise ValueError("Document IDs must be unique across tenants")
        ids.add(document["document_id"])
        processed.append(preprocess_document(document))
    return processed


if __name__ == "__main__":
    print(f"Validated {len(ingest_documents())} documents.")
