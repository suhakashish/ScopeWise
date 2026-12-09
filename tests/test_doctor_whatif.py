from pathlib import Path
import pytest

from galent.policy_doctor import find_gap_patterns, find_numeric_conflicts
from galent.whatif import project_monthly

ROOT = Path(__file__).resolve().parents[1]


def test_find_numeric_conflicts_catches_planted_meal_contradiction(tmp_path):
    (tmp_path / "meals.md").write_text(
        "# Daily Meal Policy\n"
        "- In Tier 1 cities, the daily meal limit for Grade 3 is ₹800.\n"
        "- In Tier 2 cities, the daily meal limit for Grade 3 is ₹600.\n",
        encoding="utf-8",
    )
    (tmp_path / "meals_addendum.md").write_text(
        "# Meal Exception Memo\n"
        "- For Grade 3 employees in Tier 1 cities, daily meal allowance is ₹950.\n",
        encoding="utf-8",
    )
    (tmp_path / "hotels.md").write_text(
        "# Lodging Policy\n"
        "- In Tier 1 cities, the nightly hotel cap for Grade 3 is ₹3,500.\n",
        encoding="utf-8",
    )

    conflicts = find_numeric_conflicts(tmp_path)
    assert len(conflicts) == 1
    conflict = conflicts[0]
    assert conflict["kind"] == "cross_policy_conflict"
    assert conflict["topic"] == "meal"
    assert conflict["scope"] == "grade 3, tier-1"
    assert conflict["values"] == ["800", "950"]


def test_find_numeric_conflicts_catches_grade_range_overlap(tmp_path):
    (tmp_path / "meals.md").write_text(
        "# Meals\n"
        "- In Tier 1 cities, daily meal allowance for Grades 1-3 is 800 rupees.\n"
        "- In Tier 1 cities, Grade 3 meal limit is ₹950.\n",
        encoding="utf-8",
    )

    conflicts = find_numeric_conflicts(tmp_path)
    assert len(conflicts) == 1
    assert conflicts[0]["scope"] == "grade 3, tier-1"
    assert conflicts[0]["values"] == ["800", "950"]


def test_find_numeric_conflicts_clean_on_v2_policies():
    assert find_numeric_conflicts(
        ROOT / "data" / "policies_v2",
        ROOT / "data" / "fact_sheet_v2.yaml",
    ) == []


def test_find_gap_patterns_detects_missing_category_and_clean_v2(tmp_path):
    assert find_gap_patterns(ROOT / "data" / "policies_v2") == []

    (tmp_path / "meals.md").write_text(
        "# Meals\n"
        "Grades 1-3 daily meal allowance is 800 rupees in Tier 1. Alcohol is not covered.\n",
        encoding="utf-8",
    )
    gaps = find_gap_patterns(tmp_path)
    assert any(g["kind"] == "missing_category" and g["category"] == "lodging" for g in gaps)


def test_project_monthly_math_and_repeat_blending():
    res = project_monthly(
        baseline_cost_per_conv=0.000200,
        optimized_cost_per_conv=0.000100,
        employees=500,
        convs_per_employee_month=2,
        monthly_infra_usd=10.0,
        inr_per_usd=90.0,
        repeat_fraction=0.5,
        cache_hit_cost_per_conv=0.000020,
    )
    assert res["monthly_convs"] == pytest.approx(1000.0)
    assert res["baseline_monthly_usd"] == pytest.approx(10.20)
    assert res["optimized_monthly_usd"] == pytest.approx(10.06)
    assert res["savings_usd"] == pytest.approx(0.14)
    assert res["baseline_monthly_inr"] == pytest.approx(918.0)
    assert res["optimized_monthly_inr"] == pytest.approx(905.4)
    assert res["savings_inr"] == pytest.approx(12.6)
    assert res["savings_pct"] == pytest.approx((0.14 / 10.20) * 100.0)


def test_project_monthly_uses_assumptions_defaults_and_validates():
    res = project_monthly(0.000656, 0.000290)
    assert res["employees"] == 500
    assert res["monthly_convs"] == pytest.approx(1000.0)
    assert res["baseline_monthly_usd"] == pytest.approx(0.656)
    assert res["optimized_monthly_usd"] == pytest.approx(0.290)
    assert res["savings_pct"] == pytest.approx(((0.656 - 0.290) / 0.656) * 100.0)

    with pytest.raises(ValueError):
        project_monthly(0.1, 0.05, repeat_fraction=1.5)
