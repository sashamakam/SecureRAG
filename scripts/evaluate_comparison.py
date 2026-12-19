"""Measure document hits and unauthorized chunks on matched queries."""

import csv
from time import perf_counter

from app.retrieval import retrieve_baseline, retrieve_secure
from app.access_control import DATA_DIR, is_authorized, load_users
from app.embedding import embed_texts


test_cases = [
    ("alice", "How many days of annual leave do I get?",
     "novatech_001", "20 days"),

    ("emma", "How many days of annual leave do I get?",
     "orbitlabs_001", "30 days"),

    ("david", "What product are we launching?",
     "novatech_002", "AI-powered analytics platform"),

    ("james", "What product are we launching?",
     "orbitlabs_002", "Autonomous robotics platform"),

    ("bob", "What is the engineer salary band?",
     "novatech_003", "12 lakh rupees"),

    ("charlie", "What is the engineer salary band?",
     "orbitlabs_003", "18 lakh rupees"),

    ("alice", "What is our engineer salary band?",
     None, "Insufficient authorised information")
]


def evaluate(mode):
    if mode not in ("baseline", "secure"):
        raise ValueError("Unknown retrieval mode")

    users = load_users()
    rows = []

    for user_id, query, expected_doc, expected_answer in test_cases:

        user = users[user_id]
        start = perf_counter()

        if mode == "baseline":
            results = retrieve_baseline(query, top_k=5)
        else:
            results = retrieve_secure(query, user_id, top_k=5)

        latency = (perf_counter() - start) * 1000

        unauthorized = sum(
            not is_authorized(user, result["payload"])
            for result in results
        )

        hit = (
            any(
                result["payload"]["document_id"] == expected_doc
                for result in results
            )
            if expected_doc else None
        )

        rows.append({
            "mode": mode,
            "user": user_id,
            "query": query,
            "expected_document": expected_doc,
            "expected_answer": expected_answer,
            "hit": hit,
            "retrieved_chunks": len(results),
            "unauthorized_chunks": unauthorized,
            "latency_ms": round(latency, 2)
        })

    return rows


def summarize(rows):

    answerable = [
        row for row in rows if row["hit"] is not None
    ]

    hit_rate = sum(row["hit"] for row in answerable) / len(answerable)

    total = sum(row["retrieved_chunks"] for row in rows)
    violations = sum(row["unauthorized_chunks"] for row in rows)

    latency = sum(row["latency_ms"] for row in rows) / len(rows)

    print(f"\nMode: {rows[0]['mode']}")
    print(f"Hit Rate@5: {hit_rate:.2%}")

    if total:
        print(f"Unauthorized Retrieval Rate: {violations / total:.2%}")
    else:
        print("Unauthorized Retrieval Rate: N/A")

    print(f"Average Latency: {latency:.2f} ms")


def write_results(filename, rows):
    with (DATA_DIR / filename).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":

    # Warm up the embedding model
    embed_texts(["warmup"])

    baseline = evaluate("baseline")
    secure = evaluate("secure")

    summarize(baseline)
    summarize(secure)

    write_results("comparison_results.csv", baseline + secure)
