
import csv
import pytest
from galent import config
from galent.ledger import Ledger


@pytest.fixture(autouse=True)
def test_config():
    # TEST-ONLY values. Never use these for actual project results.
    config.override("assumptions", {
        "gpu_watts": 100,
        "cpu_watts": 50,
        "kwh_price_usd": 0.2,
        "hw_price_usd": 1000,
        "hw_life_hours": 1000,
        "utilization": 0.5,
    })

    config.override("pricing", {
        "hosted": {
            "test-model": {"in": 1.0, "out": 2.0}
        }
    })

    yield
    config.clear_overrides()


def test_local_cost():
    cost = Ledger.local_cost(2)
    assert cost > 0


def test_hosted_cost():
    cost = Ledger.hosted_cost("test-model", 1000, 500)
    assert cost == pytest.approx(0.002)


def test_ledger_logging_and_total():
    ledger = Ledger("test-run", "B0")
    ledger.set_ctx("conversation-1", 0)

    ledger.log(
        stage="test_stage",
        backend="local",
        seconds=2,
    )

    assert len(ledger.rows) == 1
    assert ledger.rows[0]["stage"] == "test_stage"
    assert ledger.rows[0]["conv_id"] == "conversation-1"
    assert ledger.total() > 0


def test_save_csv(tmp_path):
    ledger = Ledger("test-run", "B0")
    ledger.set_ctx("conversation-1", 0)

    ledger.log("test_stage", "local", seconds=2)

    output = tmp_path / "ledger.csv"
    ledger.save(output)

    with open(output, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 1
    assert rows[0]["stage"] == "test_stage"


def test_hosted_call_cap():
    ledger = Ledger("test-run", "B0", max_hosted_calls=1)

    ledger.check_cap()

    with pytest.raises(RuntimeError):
        ledger.check_cap()
