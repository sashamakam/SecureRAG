"""Build a disposable local Qdrant index from the synthetic corpus."""

from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient, models

from app.chunking import build_chunks
from app.embedding import embed_chunks

DB_PATH = Path(__file__).resolve().parents[1] / "qdrant_storage"
COLLECTION_NAME = "company_documents"
VECTOR_SIZE = 384


def get_client():
    return QdrantClient(path=str(DB_PATH))


def initialize_collection(client):
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE, distance=models.Distance.COSINE
            ),
        )


def store_chunks(client, embedded_chunks):
    points = [
        models.PointStruct(
            id=str(uuid5(NAMESPACE_URL, chunk["chunk_id"])),
            vector=chunk["embedding"],
            payload={k: v for k, v in chunk.items() if k != "embedding"},
        )
        for chunk in embedded_chunks
    ]
    if points:
        client.upsert(collection_name=COLLECTION_NAME, points=points, wait=True)


def rebuild(client, chunks):
    # Replacing the demo index also removes obsolete chunks and stale grants.
    if client.collection_exists(COLLECTION_NAME):
        client.delete_collection(COLLECTION_NAME)
    initialize_collection(client)
    store_chunks(client, chunks)
    return client.count(collection_name=COLLECTION_NAME, exact=True).count


if __name__ == "__main__":
    embedded = embed_chunks(build_chunks())
    client = get_client()
    try:
        print(f"Total points stored: {rebuild(client, embedded)}")
    finally:
        client.close()
