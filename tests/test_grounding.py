
from galent.grounding import parse_tag, numbers, grounded


def test_parse_tag():
    behavior, text = parse_tag("[ANSWER] Your meal limit is 800.")
    assert behavior == "answer"
    assert text == "Your meal limit is 800."


def test_parse_clarify():
    behavior, text = parse_tag("[CLARIFY] Which grade are you?")
    assert behavior == "clarify"


def test_numbers():
    assert numbers("The limit is ₹1,000") == {"1000"}


def test_grounded_answer():
    chunks = [
        {"id": "policy-001", "text": "The meal allowance is 800 rupees."}
    ]

    answer = "[ANSWER] The meal allowance is 800. [policy-001]"

    assert grounded(answer, chunks)


def test_reject_unsupported_number():
    chunks = [
        {"id": "policy-001", "text": "The meal allowance is 800 rupees."}
    ]

    answer = "[ANSWER] The meal allowance is 1000. [policy-001]"

    assert not grounded(answer, chunks)


def test_reject_invalid_citation():
    chunks = [
        {"id": "policy-001", "text": "The meal allowance is 800 rupees."}
    ]

    answer = "[ANSWER] The meal allowance is 800. [wrong-001]"

    assert not grounded(answer, chunks)
