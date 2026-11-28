
from galent.ingest import chunk_markdown


def test_chunk_markdown():
    text = """# Meal Policy

The meal allowance is 800 rupees.

Employees must submit receipts.

# Travel Policy

Travel allowance depends on city tier.
"""

    chunks = chunk_markdown(text, "Employee Policy")

    assert len(chunks) == 2
    assert chunks[0]["id"] == "employee_policy-001"
    assert chunks[1]["id"] == "employee_policy-002"


def test_chunk_contains_section_title():
    text = """# Leave Policy

Employees receive annual leave.
"""

    chunks = chunk_markdown(text, "HR Policy")

    assert chunks[0]["section"] == "Leave Policy"
    assert "Leave Policy" in chunks[0]["text"]


def test_large_section_splits():
    paragraphs = [
        " ".join(["employee"] * 80),
        " ".join(["allowance"] * 80)
    ]

    text = "# Policy\n\n" + "\n\n".join(paragraphs)

    chunks = chunk_markdown(text, "Test", max_words=100)

    assert len(chunks) == 2