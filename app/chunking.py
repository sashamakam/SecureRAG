"""Split on word boundaries and copy the document's access policy to each chunk."""

from app.ingestion import ingest_documents


def chunk_text(text, chunk_size=12, overlap=3):
    if not 0 <= overlap < chunk_size:
        raise ValueError("Overlap must be nonnegative and smaller than chunk size")

    words = text.split()
    chunks = []
    for start in range(0, len(words), chunk_size - overlap):
        chunks.append(" ".join(words[start:start + chunk_size]))
        if start + chunk_size >= len(words):
            break
    return chunks


def chunk_document(document):
    return [
        {
            **document,
            "chunk_id": f"{document['document_id']}_chunk_{index}",
            "chunk_index": index,
            "text": text,
        }
        for index, text in enumerate(chunk_text(document["text"]), start=1)
    ]


def build_chunks():
    return [chunk for doc in ingest_documents() for chunk in chunk_document(doc)]


if __name__ == "__main__":
    print(f"Created {len(build_chunks())} chunks.")
