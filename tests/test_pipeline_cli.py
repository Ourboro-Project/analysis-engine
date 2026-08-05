from pathlib import Path

import pandas as pd
import pytest

from anova_analysis.pipeline_cli import (
    build_dv_audit,
    build_wide_panel,
    load_pipeline_long,
    run_pipeline_analysis,
)


def write_pipeline_input(path: Path) -> None:
    pd.DataFrame(
        {
            "respondent_id": ["P1", "P1", "P1", "P2", "P2", "P2"],
            "cluster_code": [1, 1, 1, 2, 2, 2],
            "cluster_label": [
                "Cluster A",
                "Cluster A",
                "Cluster A",
                "Cluster B",
                "Cluster B",
                "Cluster B",
            ],
            "wave": ["Y0", "Y1", "Y2", "Y0", "Y1", "Y2"],
            "score": [1.0, 2.0, 3.0, 3.0, None, 5.0],
        }
    ).to_csv(path, index=False)


def test_load_pipeline_long_validates_and_coerces_selected_dvs(tmp_path: Path) -> None:
    input_csv = tmp_path / "analysis_ready.csv"
    write_pipeline_input(input_csv)

    dataframe = load_pipeline_long(input_csv, ["score"])

    assert list(dataframe.columns) == [
        "respondent_id",
        "cluster_code",
        "cluster_label",
        "wave",
        "score",
    ]
    assert pd.api.types.is_numeric_dtype(dataframe["score"])


def test_build_wide_panel_uses_engine_wave_column_contract(tmp_path: Path) -> None:
    input_csv = tmp_path / "analysis_ready.csv"
    write_pipeline_input(input_csv)
    dataframe = load_pipeline_long(input_csv, ["score"])

    wide = build_wide_panel(dataframe, ["score"])

    assert list(wide.columns) == [
        "respondent_id",
        "cluster_label",
        "score_y0",
        "score_y1",
        "score_y2",
    ]
    assert wide.loc[wide["respondent_id"] == "P1", "score_y1"].iloc[0] == 2.0


def test_load_pipeline_long_rejects_duplicate_respondent_wave(tmp_path: Path) -> None:
    input_csv = tmp_path / "analysis_ready.csv"
    write_pipeline_input(input_csv)
    dataframe = pd.read_csv(input_csv)
    dataframe = pd.concat([dataframe, dataframe.iloc[[0]]], ignore_index=True)
    dataframe.to_csv(input_csv, index=False)

    with pytest.raises(ValueError, match="duplicate respondent-wave"):
        load_pipeline_long(input_csv, ["score"])


def test_load_pipeline_long_preserves_numeric_looking_respondent_ids(
    tmp_path: Path,
) -> None:
    input_csv = tmp_path / "analysis_ready.csv"
    dataframe = pd.DataFrame(
        {
            "respondent_id": ["001", "001", "001", "1", "1", "1"],
            "cluster_code": [1, 1, 1, 2, 2, 2],
            "cluster_label": ["Cluster A"] * 3 + ["Cluster B"] * 3,
            "wave": ["Y0", "Y1", "Y2", "Y0", "Y1", "Y2"],
            "score": [1, 2, 3, 4, 5, 6],
        }
    )
    dataframe.to_csv(input_csv, index=False)

    loaded = load_pipeline_long(input_csv, ["score"])

    assert set(loaded["respondent_id"]) == {"001", "1"}


def test_load_pipeline_long_rejects_noncanonical_wave_labels(tmp_path: Path) -> None:
    input_csv = tmp_path / "analysis_ready.csv"
    write_pipeline_input(input_csv)
    dataframe = pd.read_csv(input_csv, dtype=str)
    dataframe.loc[dataframe["wave"] == "Y1", "wave"] = "Y01"
    dataframe.to_csv(input_csv, index=False)

    with pytest.raises(ValueError, match="invalid wave labels"):
        load_pipeline_long(input_csv, ["score"])


def test_build_dv_audit_distinguishes_unfillable_wave_values(tmp_path: Path) -> None:
    input_csv = tmp_path / "analysis_ready.csv"
    write_pipeline_input(input_csv)
    dataframe = pd.read_csv(input_csv)
    dataframe["sparse"] = dataframe["score"]
    dataframe.loc[
        (dataframe["respondent_id"] == "P2") & (dataframe["wave"] == "Y1"),
        "sparse",
    ] = 4.0
    dataframe.loc[dataframe["wave"] == "Y0", "sparse"] = None
    dataframe.to_csv(input_csv, index=False)
    loaded = load_pipeline_long(input_csv, ["sparse"])

    audit = build_dv_audit(loaded, ["sparse"])["sparse"]

    assert audit["longitudinal_eligible_respondents"] == 2
    assert audit["longitudinal_imputed_wave_values"] == 0
    assert audit["longitudinal_unfillable_wave_values"] == 2


def test_run_pipeline_analysis_generates_reports_and_manifest(tmp_path: Path) -> None:
    input_csv = tmp_path / "analysis_ready.csv"
    rows = []
    values = {
        "P1": ("Cluster A", [1, 2, 4]),
        "P2": ("Cluster A", [2, 4, 7]),
        "P3": ("Cluster B", [5, 6, 9]),
        "P4": ("Cluster B", [7, 10, 12]),
        "P5": ("Cluster C", [10, 12, 16]),
        "P6": ("Cluster C", [12, 16, 19]),
    }
    for respondent_id, (cluster_label, scores) in values.items():
        for wave_number, score in enumerate(scores):
            rows.append(
                {
                    "respondent_id": respondent_id,
                    "cluster_code": cluster_label[-1],
                    "cluster_label": cluster_label,
                    "wave": f"Y{wave_number}",
                    "score": score,
                }
            )
    pd.DataFrame(rows).to_csv(input_csv, index=False)
    dataframe = pd.read_csv(input_csv)
    dataframe["sparse"] = dataframe["score"]
    dataframe.loc[dataframe["wave"] == "Y0", "sparse"] = None
    dataframe.to_csv(input_csv, index=False)
    output_dir = tmp_path / "reports"

    manifest = run_pipeline_analysis(
        input_csv=input_csv,
        output_dir=output_dir,
        dvs=["score", "sparse"],
    )

    assert manifest["one_way_completed_dvs"] == ["score"]
    assert manifest["longitudinal_completed_dvs"] == ["score"]
    assert "sparse" in manifest["one_way_skipped_dvs"]
    assert "sparse" in manifest["longitudinal_skipped_dvs"]
    assert manifest["dv_counts"]["score"]["longitudinal_eligible_respondents"] == 6
    assert (output_dir / "analysis_manifest.json").exists()
    assert (output_dir / "one_way" / "anova_report.html").exists()
    assert (output_dir / "one_way" / "score.docx").exists()
    assert (
        output_dir / "longitudinal" / "difference_anova_report.html"
    ).exists()
    assert (output_dir / "longitudinal" / "score_difference_anova.docx").exists()
