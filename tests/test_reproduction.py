"""Regression checks for the panel-only workflow."""

import copy

import pytest

from reproduction import BENCHMARK, check_folds, check_outputs, compare_table, prediction_rows


def test_table_comparison_accounts_for_roundoff_and_missing_values(tmp_path):
    ref = tmp_path / "ref.csv"
    run = tmp_path / "run.csv"
    ref.write_text("model,coef,p\nM1,0.12,\n")
    run.write_text("model,coef,p\nM1,0.120000000001,\n")
    stats, changes = compare_table("test", ref, run)
    assert stats["status"] == "MATCH" and stats["numbers"] == 1
    assert all(row[-1] == "MATCH" for row in changes)
    run.write_text("model,coef,p\nM2,0.12,0\n")
    stats, changes = compare_table("test", ref, run)
    assert stats["status"] == "FAIL"
    assert [row[2] for row in changes if row[-1] == "FAIL"] == ["model", "p"]


@pytest.mark.parametrize("bad", ["value\n0.1\n", "coef\n0.1\n0.1\n", "coef\n0.1,2\n"])
def test_schema_and_row_counts_must_match(tmp_path, bad):
    ref = tmp_path / "ref.csv"
    run = tmp_path / "run.csv"
    ref.write_text("coef\n0.1\n")
    run.write_text(bad)
    with pytest.raises(ValueError):
        compare_table("test", ref, run)


def test_review_only_applies_to_the_xgboost_score(tmp_path):
    ref = tmp_path / "ref.csv"
    run = tmp_path / "run.csv"
    text = 'model,r2\n"XGBoost, GroupKFold",0.453\nLinear,0.38\n'
    ref.write_text(text)
    run.write_text(text.replace("0.453", "0.455"))
    stats, changes = compare_table(BENCHMARK, ref, run)
    assert stats["status"] == "REVIEW" and sum(row[-1] == "REVIEW" for row in changes) == 1
    for bad in (text.replace("0.38", "0.39"), text.replace("0.453", "nan")):
        run.write_text(bad)
        assert compare_table(BENCHMARK, ref, run)[0]["status"] == "FAIL"


def test_reproduction_needs_a_complete_inventory(tmp_path):
    with pytest.raises(ValueError, match="Incomplete reference"):
        check_outputs(tmp_path, tmp_path)


def test_predictive_metrics_cannot_be_nonfinite():
    with pytest.raises(ValueError, match="Non-finite"):
        list(prediction_rows({"base": {"oof_r2_mean": float("inf")}}))


@pytest.fixture
def cv_results():
    base = [
        {"fold": i + 1, "n_test": 788, "test_country_ids": list(range(i * 19, (i + 1) * 19))}
        for i in range(5)
    ]
    tuned = copy.deepcopy(base)
    for entry in tuned:
        training = sorted(set(range(95)) - set(entry["test_country_ids"]))
        entry["validation_country_ids"] = [training[i::3] for i in range(3)]
    return {"base": {"folds": base}, "tuned": {"folds": tuned}}


def test_inner_validation_excludes_held_out_countries(cv_results):
    check_folds(cv_results)
    cv_results["tuned"]["folds"][0]["validation_country_ids"][0][0] = 0
    with pytest.raises(ValueError, match="inner fold"):
        check_folds(cv_results)


def test_tuning_must_reuse_the_outer_split(cv_results):
    cv_results["tuned"]["folds"][0]["test_country_ids"][0] = 19
    with pytest.raises(ValueError, match="outer fold"):
        check_folds(cv_results)
