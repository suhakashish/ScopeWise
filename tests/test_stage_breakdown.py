from eval.stage_breakdown import analyze


def test_stage_breakdown_calculates_totals(tmp_path, capsys):
    ledger = tmp_path / "test_ledger.csv"

    ledger.write_text(
        "stage,cost_usd,seconds\n"
        "llm_generate,0.010,2.0\n"
        "llm_generate,0.020,3.0\n"
        "retrieval,0.005,1.0\n",
        encoding="utf-8"
    )

    analyze(ledger)

    output = capsys.readouterr().out

    assert "llm_generate" in output
    assert "retrieval" in output
    assert "0.030000" in output
    assert "5.000" in output