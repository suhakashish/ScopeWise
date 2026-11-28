from galent.memory import Conversation


def test_grade_extraction():
    conv = Conversation("test1")
    conv.update_slots("I am in grade 5")

    assert conv.slots["grade"] == "5"


def test_category_detection():
    conv = Conversation("test2")
    conv.update_slots("What is my meal allowance?")

    assert conv.category == "meal"


def test_missing_slots():
    conv = Conversation("test3")
    conv.update_slots("What is the travel allowance for grade 5?")

    assert conv.slots["grade"] == "5"
    assert "city_tier" in conv.missing()


def test_clarification():
    conv = Conversation("test4")
    conv.update_slots("I need travel allowance for grade 5")

    assert conv.clarify_text() == "Which city tier applies to you?"


def test_signature():
    conv = Conversation("test5")
    conv.update_slots("meal allowance for grade 5")

    assert conv.signature() == ("meal", "5")


def test_conversation_history():
    conv = Conversation("test6")
    conv.add("user", "Hello")
    conv.add("assistant", "Hi!")

    assert len(conv.history(compress=False)) == 2