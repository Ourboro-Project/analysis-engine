from pathlib import Path

import pandas as pd
from docx import Document

from anova_analysis.models import ANOVAResult
from anova_analysis.reporting.exporter import export_anova_to_csv, export_anova_to_docx


def make_result(*, wave_label: str, significant: bool, posthoc_df: pd.DataFrame | None) -> ANOVAResult:
    p_value = 0.01 if significant else 0.25
    return ANOVAResult(
        group_stats=pd.DataFrame(
            {
                "cluster_label": ["Cluster A", "Cluster B"],
                "N": [10, 12],
                "Mean": [1.2, 2.4],
                "SD": [0.4, 0.5],
                "SE": [0.13, 0.14],
            }
        ),
        dv="housing_score",
        SSB=4.5,
        SSW=8.5,
        SST=13.0,
        df_between=1,
        df_within=20,
        MSB=4.5,
        MSW=0.425,
        F=10.59,
        p=p_value,
        wave_label=wave_label,
        eta_squared=0.18 if significant else None,
        posthoc_df=posthoc_df,
    )


def make_results() -> list[dict[str, object]]:
    posthoc = pd.DataFrame(
        {
            "A": ["Cluster A"],
            "B": ["Cluster B"],
            "diff": [1.2],
            "p_tukey": [0.01],
            "hedges": [0.8],
            "T": [3.1],
            "se": [0.25],
        }
    )
    return [
        {
            "dv": "housing_score",
            "wave_means": pd.DataFrame(
                {"Y0": [1.2, 2.0], "Y1": [1.4, 2.2], "Y2": [1.6, 2.4]},
                index=["Cluster A", "Cluster B"],
            ),
            "by_wave": {
                "Y0": make_result(wave_label="Y0", significant=True, posthoc_df=posthoc),
                "Y1": make_result(wave_label="Y1", significant=False, posthoc_df=None),
            },
        }
    ]


def test_export_anova_to_csv_writes_sections(tmp_path: Path) -> None:
    export_anova_to_csv(make_results(), tmp_path)

    output = tmp_path / "housing_score.csv"
    assert output.exists()

    frame = pd.read_csv(output)
    assert "Section" in frame.columns
    assert "Table 1 - Wave Mean Trends" in frame["Section"].values
    assert "Y0 - ANOVA Summary" in frame["Section"].values
    assert "Y0 - Post-hoc" in frame["Section"].values
    assert "Y1 - Post-hoc" not in frame["Section"].values


def test_export_anova_to_docx_writes_report_with_headings(tmp_path: Path) -> None:
    export_anova_to_docx(make_results(), tmp_path)

    output = tmp_path / "housing_score.docx"
    assert output.exists()

    document = Document(output)
    paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text]
    assert "One-Way ANOVA Report: Housing Score" in paragraphs
    assert "Overview Across Waves" in paragraphs
    assert "Detailed ANOVA Results by Wave" in paragraphs
    assert "Wave: Y0" in paragraphs
    assert "Wave: Y1" in paragraphs


def test_export_anova_to_docx_handles_missing_posthoc_results(tmp_path: Path) -> None:
    results = make_results()
    results[0]["by_wave"] = {"Y1": make_result(wave_label="Y1", significant=False, posthoc_df=None)}

    export_anova_to_docx(results, tmp_path)

    assert (tmp_path / "housing_score.docx").exists()
