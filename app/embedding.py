"""Encode queries and indexed passages with the same normalized MiniLM model."""

from functools import lru_cache

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def _model():
    # Avoid downloading or loading weights for health checks and unit tests.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME, device="cpu")


def embed_texts(texts):
    return _model().encode(texts, normalize_embeddings=True)


def embed_chunks(chunks):
    vectors = embed_texts([chunk["text"] for chunk in chunks])
    return [
        {**chunk, "embedding": vector.tolist()}
        for chunk, vector in zip(chunks, vectors)
    ]


if __name__ == "__main__":
    from app.chunking import build_chunks

    embedded = embed_chunks(build_chunks())
    print(f"Embedded {len(embedded)} chunks in {len(embedded[0]['embedding'])} dimensions.")
