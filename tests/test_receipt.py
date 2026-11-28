import json

from galent.receipt import create_receipt


def test_receipt_creation(tmp_path):
    output = tmp_path / "receipt.json"

    receipt = create_receipt("B0", output)

    assert output.exists()
    saved = json.loads(output.read_text(encoding="utf-8"))

    assert saved["project"] == "ScopeWise"
    assert saved["config"] == "B0"
    assert "python_version" in saved
    assert "models_config_sha256" in saved