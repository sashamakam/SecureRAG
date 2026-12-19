# SecureRAG

**Can a search engine find the right document and still leak information?** In this demo, an unrestricted search found the right document for every answerable question. It also returned 23 chunks the person asking was not allowed to see.

SecureRAG is a local FastAPI prototype for question answering across two fictional companies. It resolves the caller from a bearer token, applies document permissions inside Qdrant and checks each returned chunk before sending context to Qwen through Ollama.

[Retrieval comparison](results/retrieval.csv) · [Policy](app/access_control.py) · [Tests](tests/test_access.py) · [API](app/main.py)

## What changed in retrieval

Both runs use the same 13 chunks, MiniLM embeddings, cosine similarity and a limit of five results. The fixture contains six documents, six users and seven questions.

| Measure | Unrestricted search | Permission-filtered search |
| --- | ---: | ---: |
| Answerable queries with an expected document in the top five | 6 / 6 | 6 / 6 |
| Unauthorized chunks across all seven queries | 23 / 35 | 0 / 23 |
| Unauthorized share of returned chunks | 65.71% | 0% |

The seventh question asks for salary information as an employee with no access to salary records. It counts toward the permission check only. The filter can return fewer than five chunks. It can also return permitted passages that do not answer the question. This experiment measures retrieval on synthetic data. Generated answers, abstention and citation accuracy still need separate evaluation.

## Follow a request

1. [Ingest and chunk](app/chunking.py) the documents into 12-word windows with three words of overlap. Each chunk keeps the original tenant ID, classification level, role list and user grants.
2. [Embed and index](app/vector_store.py) the text as normalized 384-dimensional vectors. Qdrant stores the metadata with each vector.
3. [Authenticate](app/authentication.py) the bearer token against local digests. The request body accepts only a question and an optional result limit.
4. [Filter before ranking](app/retrieval.py). Require the same tenant, sufficient clearance, and either a matching role or a direct grant. A failed second check stops generation.
5. [Build the prompt](app/generation.py) with numbered excerpts and return an answer alongside a source map. Empty retrieval skips Ollama.

For example, Alice and Emma ask the same annual leave question. Alice can retrieve NovaTech’s handbook (20 days). Emma can retrieve Orbit Labs’ handbook (30 days). A shared role alone cannot cross that boundary.

## Reproduce the comparison

Use Python 3.11 or the original Python 3.9 environment. Run these commands from the repository root. The first indexing run downloads `sentence-transformers/all-MiniLM-L6-v2`. The tests use an in-memory database and need no model downloads.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m app.vector_store
python -m scripts.evaluate_comparison
```

The index command rebuilds the local demo collection from [the fixtures](data/). Repeat it when permissions or content change. Fresh results go to `data/comparison_results.csv`. The [saved run](results/retrieval.csv) includes per-query counts and machine-dependent timings. Neither evaluation path needs Ollama.

## Try the authenticated API

Start [Ollama](https://ollama.com/) locally, then run the following with the virtual environment active.

```sh
ollama pull qwen2.5:3b
python -m scripts.create_tokens
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The token script prints credentials once and refuses to overwrite an existing file. Keep them private. Open [Swagger UI](http://127.0.0.1:8000/docs), select **Authorize**, paste Alice’s token and try `POST /query/secure` with this body.

```json
{"query": "How many days of annual leave do I get?", "top_k": 5}
```

Switch to Emma’s token and compare the source IDs. `GET /health` checks the web process only. Use a single API worker and stop the API before rebuilding the embedded index.

## Scope

The backend, local authentication and comparison harness are implemented. A frontend, a larger adversarial test set and deployment are future work. File-based credentials have no expiry or automated rotation. The unrestricted comparator is for offline experiments with the bundled fixtures and has no public route.
