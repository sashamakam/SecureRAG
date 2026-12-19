"""Exercise the policy, the real Qdrant filter and the HTTP boundary offline."""

import hashlib
import json
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from qdrant_client import QdrantClient

from app.access_control import build_access_filter, get_user, is_authorized, load_users
from app.chunking import build_chunks, chunk_text
from app.generation import generate_from_results
from app.ingestion import load_documents, validate_document
from app.main import app
from app.retrieval import retrieve_secure
from app.vector_store import COLLECTION_NAME, VECTOR_SIZE, rebuild


class PolicyTests(unittest.TestCase):
    def test_valid_metadata(self):
        doc = load_documents()[0]
        for key, value in [
            ("tenant_id", "  "), ("allowed_roles", "HR"),
            ("allowed_users", [None]), ("classification_level", True),
        ]:
            with self.subTest(field=key), self.assertRaises(ValueError):
                validate_document({**doc, key: value})

    def test_overlap_and_stop(self):
        self.assertEqual(chunk_text("a b c d e", 3, 1), ["a b c", "c d e"])
        with self.assertRaises(ValueError):
            chunk_text("x", 3, 3)

    def test_grants_do_not_override_tenant_or_clearance(self):
        user = get_user("alice")
        doc = {**load_documents()[0], "allowed_roles": [], "allowed_users": ["alice"]}
        self.assertTrue(is_authorized(user, doc))
        self.assertFalse(is_authorized(user, {**doc, "tenant_id": "orbitlabs"}))
        self.assertFalse(is_authorized(user, {**doc, "classification_level": 2}))
        self.assertFalse(is_authorized(user, {**doc, "allowed_users": []}))

    def test_qdrant_matches_expected_documents(self):
        # This independent table catches errors shared by the two policy functions.
        expected = {
            "alice": {"novatech_001"}, "emma": {"orbitlabs_001"},
            "david": {"novatech_001", "novatech_002"},
            "james": {"orbitlabs_001", "orbitlabs_002"},
            "bob": {"novatech_001", "novatech_003"},
            "charlie": {"orbitlabs_001", "orbitlabs_003"},
        }
        db = QdrantClient(":memory:")
        self.addCleanup(db.close)
        vector = [1.0] + [0.0] * (VECTOR_SIZE - 1)
        chunks = [{**c, "embedding": vector} for c in build_chunks()]
        self.assertEqual(rebuild(db, chunks), 13)
        for uid, user in load_users().items():
            points = db.query_points(
                COLLECTION_NAME, query=vector, query_filter=build_access_filter(user),
                limit=20, with_payload=True,
            ).points
            wanted = {c["chunk_id"] for c in chunks if c["document_id"] in expected[uid]}
            self.assertEqual({p.payload["chunk_id"] for p in points}, wanted, uid)
        self.assertEqual(rebuild(db, chunks[:1]), 1)

    def test_unexpected_payload_stops_generation(self):
        with patch("app.retrieval._search", return_value=[{"payload": load_documents()[2]}]):
            with self.assertRaises(RuntimeError):
                retrieve_secure("salary", "alice")

    def test_empty_results_skip_ollama(self):
        with patch("app.generation.ollama_client.chat") as chat:
            self.assertEqual(generate_from_results("question", [])["sources"], {})
            chat.assert_not_called()


class ApiTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "token_hashes.json"
        token = secrets.token_urlsafe(20)
        self.headers = {"Authorization": f"Bearer {token}"}
        self.path.write_text(json.dumps({"alice": hashlib.sha256(token.encode()).hexdigest()}))
        directory = patch("app.authentication.DATA_DIR", self.path.parent)
        directory.start()
        self.addCleanup(directory.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def post(self, **data):
        return self.client.post("/query/secure", headers=self.headers, json=data)

    def test_public_health_and_no_unfiltered_route(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "healthy"})
        self.assertEqual(self.client.post("/query/baseline").status_code, 404)

    def test_rejects_missing_or_invalid_tokens(self):
        for headers in ({}, {"Authorization": "Bearer wrong"}):
            result = self.client.post("/query/secure", headers=headers, json={"query": "x"})
            self.assertEqual(result.status_code, 401)

    def test_missing_store_fails_closed(self):
        self.path.unlink()
        self.assertEqual(self.post(query="x").status_code, 503)

    def test_validation(self):
        for body in ({"query": "   "}, {"query": "x", "user_id": "bob"},
                     {"query": "x", "top_k": 0}, {"query": "x", "top_k": 21}):
            self.assertEqual(self.post(**body).status_code, 422)

    def test_token_sets_the_identity(self):
        with patch("app.main.generate_secure_answer", return_value={"sources": {}}) as answer:
            self.assertEqual(self.post(query=" leave ").status_code, 200)
            answer.assert_called_once_with("leave", "alice", 5)


if __name__ == "__main__":
    unittest.main()
