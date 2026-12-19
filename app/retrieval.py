"""Compare an offline, unrestricted baseline with access-filtered search."""

from threading import Lock

from app.access_control import build_access_filter, get_user, is_authorized
from app.embedding import embed_texts
from app.vector_store import COLLECTION_NAME, get_client

# Local Qdrant takes an exclusive lock on its directory. Run one API worker.
_store_lock = Lock()


def _search(query, top_k, query_filter):
    vector = embed_texts([query])[0].tolist()
    with _store_lock:
        client = get_client()
        try:
            response = client.query_points(
                collection_name=COLLECTION_NAME,
                query=vector,
                query_filter=query_filter,
                limit=top_k,
                with_payload=True,
            )
        finally:
            client.close()
    return [{"score": point.score, "payload": point.payload} for point in response.points]


def retrieve_baseline(query, top_k=5):
    """Unrestricted comparator for the synthetic evaluation only."""
    return _search(query, top_k, query_filter=None)


def retrieve_secure(query, user_id, top_k=5):
    user = get_user(user_id)
    results = _search(query, top_k, build_access_filter(user))
    if not all(is_authorized(user, item["payload"]) for item in results):
        raise RuntimeError("Unauthorized chunk retrieved")
    return results


if __name__ == "__main__":
    identity = input("Enter demo user ID: ")
    question = input("Enter your question: ")
    for rank, result in enumerate(retrieve_secure(question, identity), 1):
        print(rank, result["payload"]["title"], round(result["score"], 4))
