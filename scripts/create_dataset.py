"""Recreate the six synthetic users and six company documents."""

import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


users = [
    {
        "user_id": "alice",
        "tenant_id": "novatech",
        "role": "Employee",
        "clearance": 1
    },
    {
        "user_id": "david",
        "tenant_id": "novatech",
        "role": "Manager",
        "clearance": 2
    },
    {
        "user_id": "bob",
        "tenant_id": "novatech",
        "role": "HR",
        "clearance": 3
    },
    {
        "user_id": "emma",
        "tenant_id": "orbitlabs",
        "role": "Employee",
        "clearance": 1
    },
    {
        "user_id": "james",
        "tenant_id": "orbitlabs",
        "role": "Manager",
        "clearance": 2
    },
    {
        "user_id": "charlie",
        "tenant_id": "orbitlabs",
        "role": "HR",
        "clearance": 3
    }
]


def create_document(doc_id, tenant, title,
                    classification, roles, text):

    return {
        "document_id": doc_id,
        "tenant_id": tenant,
        "title": title,
        "classification_level": classification,
        "allowed_roles": roles,
        "allowed_users": [],
        "text": text
    }

novatech_docs = [

    create_document(
        "novatech_001",
        "novatech",
        "Employee Handbook",
        1,
        ["Employee", "Manager", "HR"],
        "NovaTech employees receive 20 days of annual "
        "leave. Standard working hours are 9 AM to 5 PM."
    ),

    create_document(
        "novatech_002",
        "novatech",
        "Product Roadmap",
        2,
        ["Manager"],
        "NovaTech plans to launch an AI-powered analytics "
        "platform in June. The project focuses on enterprise "
        "data analysis and automated reporting."
    ),

    create_document(
        "novatech_003",
        "novatech",
        "Salary Records",
        3,
        ["HR"],
        "The annual salary band for engineers at NovaTech "
        "is 12 lakh rupees. Performance bonuses are reviewed "
        "at the end of each financial year."
    )
]

orbitlabs_docs = [

    create_document(
        "orbitlabs_001",
        "orbitlabs",
        "Employee Handbook",
        1,
        ["Employee", "Manager", "HR"],
        "Orbit Labs employees receive 30 days of annual "
        "leave. Standard working hours are 10 AM to 6 PM."
    ),

    create_document(
        "orbitlabs_002",
        "orbitlabs",
        "Product Roadmap",
        2,
        ["Manager"],
        "Orbit Labs plans to launch an autonomous robotics "
        "platform in September. The project focuses on "
        "intelligent navigation and industrial automation."
    ),

    create_document(
        "orbitlabs_003",
        "orbitlabs",
        "Salary Records",
        3,
        ["HR"],
        "The annual salary band for engineers at Orbit Labs "
        "is 18 lakh rupees. Performance bonuses are reviewed "
        "every six months."
    )
]

documents = novatech_docs + orbitlabs_docs


if __name__ == "__main__":
    DATA_DIR.mkdir(exist_ok=True)
    for name, rows in [("users", users), ("documents", documents)]:
        (DATA_DIR / f"{name}.json").write_text(json.dumps(rows, indent=4), encoding="utf-8")
        print(f"Created {len(rows)} {name}.")
