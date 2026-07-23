import pandas as pd

from anova_analysis.strategies.paired_ttest import run_paired_ttest
from anova_analysis.services.paired_ttest_service import run_paired_ttest_service


def test_run_paired_ttest_calculates_mean_change_and_statistics():
    df = pd.DataFrame({
        "happiness_diff_y1_y0": [
            1,
            2,
            3,
            4,
            5,
        ]
    })

    result = run_paired_ttest(
        df,
        "happiness_diff_y1_y0",
        "Y1-Y0",
    )

    assert result.mean_change == 3.0
    assert result.comparison == "Y1-Y0"
    assert result.t is not None
    assert result.p is not None


def test_run_paired_ttest_service_returns_expected_structure():

    df = pd.DataFrame({
        "happiness_y0": [10, 15, 20, 25],
        "happiness_y1": [12, 18, 23, 28],
        "happiness_y2": [14, 20, 25, 31],
    })

    results = run_paired_ttest_service(
        df,
        dv_list=["happiness"],
    )

    assert len(results) == 1
    assert results[0]["dv"] == "happiness"

    assert set(results[0]["paired_ttest_results"].keys()) == {
        "Y1-Y0",
        "Y2-Y0",
        "Y2-Y1",
    }

    for result in results[0]["paired_ttest_results"].values():
        assert result.mean_change is not None
        assert result.t is not None
        assert result.p is not None


def test_run_paired_ttest_service_handles_missing_values():

    df = pd.DataFrame({
        "happiness_y0": [10, 20, 30],
        "happiness_y1": [12, None, 36],
        "happiness_y2": [15, 30, None],
    })

    results = run_paired_ttest_service(
        df,
        dv_list=["happiness"],
    )

    paired = results[0]["paired_ttest_results"]

    assert paired["Y1-Y0"].mean_change == 4
    assert paired["Y2-Y0"].mean_change == 2.5
    assert paired["Y2-Y1"].mean_change == -1.5