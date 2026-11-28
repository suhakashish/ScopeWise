from types import SimpleNamespace

from galent.evalkit import score_turn


def test_score_turn_correct_answer():
    result = SimpleNamespace(
        text="Employees receive a meal allowance of 200.",
        behavior="answer"
    )

    expected = {
        "behavior": "answer",
        "include": ["meal allowance", "200"],
        "exclude": ["not eligible"]
    }

    assert score_turn(result, expected)


def test_score_turn_wrong_behavior():
    result = SimpleNamespace(
        text="Employees receive a meal allowance of 200.",
        behavior="clarify"
    )

    expected = {
        "behavior": "answer",
        "include": ["200"]
    }

    assert not score_turn(result, expected)


def test_score_turn_forbidden_text():
    result = SimpleNamespace(
        text="Employees receive a meal allowance of 200. Not eligible.",
        behavior="answer"
    )

    expected = {
        "behavior": "answer",
        "include": ["200"],
        "exclude": ["not eligible"]
    }

    assert not score_turn(result, expected)