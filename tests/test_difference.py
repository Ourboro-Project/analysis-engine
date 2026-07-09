import pandas as pd
import pytest

from anova_analysis.modules.difference import find_wave_columns, fill_missing_wave_values, add_difference_variables
from anova_analysis.services.anova_service import run_difference_anova_service


def test_find_wave_columns_handles_wave_pattern_and_case():

    df = pd.DataFrame({
        "happiness_y0": [10],
        "happiness_Y1": [20],
        "happiness_y2": [30],
        "not_related": [100],
    })

    result = find_wave_columns(df, "happiness")

    assert result == {
        0: "happiness_y0",
        1: "happiness_Y1",
        2: "happiness_y2",
    }


def test_find_wave_columns_requires_at_least_two_waves():

    df = pd.DataFrame({
        "happiness_y0": [10],
    })

    with pytest.raises(
        ValueError,
        match="At least two waves are required"
        ):
        find_wave_columns(df, "happiness")


def test_fill_missing_wave_values_fills_using_respondent_mean():

    df = pd.DataFrame({
        "happiness_y0": [10, 20],
        "happiness_y1": [20, None],
        "happiness_y2": [30, 40],
    })

    result = fill_missing_wave_values(
        df,
        [
            "happiness_y0",
            "happiness_y1",
            "happiness_y2",
        ],
    )

    # Second respondent:
    # (20 + 40) / 2 = 30
    assert result.loc[1, "happiness_y1"] == 30


def test_fill_missing_wave_values_returns_no_missing_values():

    df = pd.DataFrame({
        "happiness_y0": [10, 20],
        "happiness_y1": [None, 25],
        "happiness_y2": [30, 40],
    })

    result = fill_missing_wave_values(
        df,
        [
            "happiness_y0",
            "happiness_y1",
            "happiness_y2",
        ],
    )

    assert not result[
        [
            "happiness_y0",
            "happiness_y1",
            "happiness_y2",
        ]
    ].isna().any().any()


def test_fill_missing_wave_values_raises_when_all_waves_missing():

    df = pd.DataFrame({
        "happiness_y0": [None],
        "happiness_y1": [None],
        "happiness_y2": [None],
    })

    with pytest.raises(
        ValueError,
        match="Cannot fill missing values when all wave responses are missing"
    ):
        fill_missing_wave_values(
            df,
            [
                "happiness_y0",
                "happiness_y1",
                "happiness_y2",
            ],
        )


def test_add_difference_variables_creates_difference_columns():

    df = pd.DataFrame({
        "happiness_y0": [10],
        "happiness_y1": [15],
        "happiness_y2": [20],
    })

    wave_columns = {
        0: "happiness_y0",
        1: "happiness_y1",
        2: "happiness_y2",
    }

    result = add_difference_variables(
        df,
        "happiness",
        wave_columns,
    )

    assert result == [
        {
            "column": "happiness_diff_y1_y0",
            "label": "Y1-Y0",
        },
        {
            "column": "happiness_diff_y2_y0",
            "label": "Y2-Y0",
        },
        {
            "column": "happiness_diff_y2_y1",
            "label": "Y2-Y1",
        },
    ]

    assert df.loc[0, "happiness_diff_y1_y0"] == 5
    assert df.loc[0, "happiness_diff_y2_y1"] == 5


def test_run_difference_anova_service_returns_expected_structure():

    df = pd.DataFrame({
        "cluster_label": [
            "A", "A",
            "B", "B",
            "C", "C",
        ],
        "happiness_y0": [
            10, 15,
            20, 21,
            28, 35,
        ],
        "happiness_y1": [
            15, 18,
            19, 17,
            30, 30,
        ],
        "happiness_y2": [
            19, 21,
            18, 22,
            33, 29,
        ],
    })

    results = run_difference_anova_service(
        df,
        iv="cluster_label",
        dv_list=["happiness"],
    )

    assert len(results) == 1

    assert results[0]["dv"] == "happiness"

    assert set(
        results[0]["difference_results"].keys()
    ) == {
        "Y1-Y0",
        "Y2-Y0",
        "Y2-Y1",
    }