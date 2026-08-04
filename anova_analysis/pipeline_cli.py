from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from anova_analysis.reporting.exporter import (
    export_anova_to_csv,
    export_anova_to_docx,
    export_difference_anova_to_csv,
    export_difference_anova_to_docx,
)
from anova_analysis.reporting.report import (
    generate_full_difference_html_report,
    generate_full_html_report,
)
from anova_analysis.services.anova_service import (
    run_anova_service,
    run_difference_anova_service,
)
from anova_analysis.services.paired_ttest_service import run_paired_ttest_service


RESPONDENT_ID = "respondent_id"
CLUSTER_LABEL = "cluster_label"
WAVE = "wave"
PIPELINE_METADATA = {RESPONDENT_ID, "cluster_code", CLUSTER_LABEL, WAVE}
EXPECTED_WAVES = {"Y0", "Y1", "Y2"}


def file_sha256(path: Path) -> str:
    """Return a SHA-256 digest for an input or generated artifact."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_pipeline_long(input_csv: Path, dvs: list[str]) -> pd.DataFrame:
    """Read and validate the pipeline's long-format analysis handoff."""
    dataframe = pd.read_csv(
        input_csv,
        dtype={
            RESPONDENT_ID: "string",
            "cluster_code": "string",
            CLUSTER_LABEL: "string",
            WAVE: "string",
        },
        keep_default_na=False,
        low_memory=False,
    )
    selected_dvs = list(dict.fromkeys(dvs))
    required = PIPELINE_METADATA | set(selected_dvs)
    missing = sorted(required - set(dataframe.columns))
    if missing:
        raise ValueError("Pipeline input is missing columns: " + ", ".join(missing))

    if not selected_dvs:
        raise ValueError("At least one dependent variable is required.")

    for column in [RESPONDENT_ID, CLUSTER_LABEL, WAVE]:
        dataframe[column] = dataframe[column].fillna("").astype(str).str.strip()
        if dataframe[column].eq("").any():
            raise ValueError(f"Pipeline input contains blank {column} values.")

    dataframe[WAVE] = dataframe[WAVE].str.upper()
    invalid_waves = sorted(
        wave for wave in dataframe[WAVE].unique() if not _is_wave_label(wave)
    )
    if invalid_waves:
        raise ValueError("Pipeline input contains invalid wave labels: " + ", ".join(invalid_waves))
    waves = set(dataframe[WAVE].unique())
    if waves != EXPECTED_WAVES:
        raise ValueError(
            "Pipeline input must contain canonical waves Y0, Y1, and Y2; found: "
            + ", ".join(sorted(waves))
        )

    duplicates = dataframe.duplicated([RESPONDENT_ID, WAVE])
    if duplicates.any():
        examples = dataframe.loc[duplicates, [RESPONDENT_ID, WAVE]].head(10)
        formatted = [
            f"{row[RESPONDENT_ID]}:{row[WAVE]}" for _, row in examples.iterrows()
        ]
        raise ValueError(
            "Pipeline input contains duplicate respondent-wave rows: "
            + ", ".join(formatted)
        )

    label_counts = dataframe.groupby(RESPONDENT_ID)[CLUSTER_LABEL].nunique()
    conflicting_labels = sorted(label_counts[label_counts > 1].index.astype(str))
    if conflicting_labels:
        raise ValueError(
            "Respondents have conflicting cluster labels: "
            + ", ".join(conflicting_labels[:10])
        )

    for dv in selected_dvs:
        original = dataframe[dv]
        numeric = pd.to_numeric(original, errors="coerce")
        nonempty = original.notna() & original.astype(str).str.strip().ne("")
        invalid = nonempty & numeric.isna()
        if invalid.any():
            raise ValueError(f"Dependent variable '{dv}' contains non-numeric values.")
        finite = numeric.dropna().map(np.isfinite)
        if not finite.all():
            raise ValueError(f"Dependent variable '{dv}' contains non-finite values.")
        dataframe[dv] = numeric

    return dataframe[[RESPONDENT_ID, "cluster_code", CLUSTER_LABEL, WAVE, *selected_dvs]]


def _is_wave_label(value: str) -> bool:
    if len(value) < 2 or value[0] != "Y" or not value[1:].isdigit():
        return False
    return value == f"Y{int(value[1:])}"


def build_wide_panel(dataframe: pd.DataFrame, dvs: list[str]) -> pd.DataFrame:
    """Pivot pipeline long rows to the engine's longitudinal wide contract."""
    labels = dataframe[[RESPONDENT_ID, CLUSTER_LABEL]].drop_duplicates()
    wide = labels.set_index(RESPONDENT_ID)

    for dv in dvs:
        values = dataframe.pivot(index=RESPONDENT_ID, columns=WAVE, values=dv)
        values = values.rename(columns={wave: f"{dv}_{wave.lower()}" for wave in values})
        wide = wide.join(values, how="left")

    return wide.reset_index()


def build_dv_audit(dataframe: pd.DataFrame, dvs: list[str]) -> dict[str, Any]:
    """Record observed and longitudinal eligibility counts for each DV."""
    audit: dict[str, Any] = {}
    for dv in dvs:
        observed = dataframe[dv].notna()
        wide = dataframe.pivot(index=RESPONDENT_ID, columns=WAVE, values=dv)
        available_waves = wide.notna().sum(axis=1)
        longitudinal_eligible = available_waves >= 2
        eligible_values = wide.loc[longitudinal_eligible]
        missing_eligible_values = eligible_values.isna()
        fillable_waves = eligible_values.notna().any(axis=0)
        audit[dv] = {
            "observed_rows": int(observed.sum()),
            "observed_respondents": int(
                dataframe.loc[observed, RESPONDENT_ID].nunique()
            ),
            "observed_rows_by_wave": {
                wave: int(count)
                for wave, count in dataframe.loc[observed, WAVE]
                .value_counts()
                .sort_index()
                .items()
            },
            "longitudinal_eligible_respondents": int(longitudinal_eligible.sum()),
            "longitudinal_excluded_respondents": int((~longitudinal_eligible).sum()),
            "longitudinal_imputed_wave_values": int(
                missing_eligible_values.loc[:, fillable_waves].sum().sum()
            ),
            "longitudinal_unfillable_wave_values": int(
                missing_eligible_values.loc[:, ~fillable_waves].sum().sum()
            ),
        }
    return audit


def run_pipeline_analysis(
    *,
    input_csv: Path,
    output_dir: Path,
    dvs: list[str],
) -> dict[str, Any]:
    """Run one-way, difference, and paired analyses from pipeline output."""
    if output_dir.exists():
        raise ValueError(f"Output directory already exists: {output_dir}")
    staging_dir = output_dir.with_name(f".{output_dir.name}.staging")
    if staging_dir.exists():
        raise ValueError(f"Staging directory already exists: {staging_dir}")

    selected_dvs = list(dict.fromkeys(dvs))
    input_hash = file_sha256(input_csv)
    long_df = load_pipeline_long(input_csv, selected_dvs)
    wide_df = build_wide_panel(long_df, selected_dvs)
    dv_audit = build_dv_audit(long_df, selected_dvs)

    one_way_results = []
    one_way_skipped: dict[str, str] = {}
    for dv in selected_dvs:
        analysis_df = long_df[[CLUSTER_LABEL, WAVE, dv]].dropna(subset=[dv])
        observed_waves = set(analysis_df[WAVE].unique())
        missing_waves = sorted(EXPECTED_WAVES - observed_waves)
        if missing_waves:
            one_way_skipped[dv] = "No observed values for waves: " + ", ".join(
                missing_waves
            )
            continue
        try:
            one_way_results.extend(
                run_anova_service(
                    analysis_df,
                    iv=CLUSTER_LABEL,
                    dv_list=[dv],
                    wave_col=WAVE,
                )
            )
        except ValueError as exc:
            one_way_skipped[dv] = str(exc)

    difference_results = []
    paired_results = []
    longitudinal_skipped: dict[str, str] = {}
    for dv in selected_dvs:
        if dv_audit[dv]["longitudinal_unfillable_wave_values"]:
            longitudinal_skipped[dv] = (
                "At least one wave has no observed values in the longitudinal "
                "eligible population."
            )
            continue
        try:
            difference_results.extend(
                run_difference_anova_service(
                    wide_df,
                    iv=CLUSTER_LABEL,
                    dv_list=[dv],
                )
            )
            paired_results.extend(
                run_paired_ttest_service(
                    wide_df,
                    dv_list=[dv],
                )
            )
        except ValueError as exc:
            longitudinal_skipped[dv] = str(exc)
            if difference_results and difference_results[-1]["dv"] == dv:
                difference_results.pop()

    if not one_way_results:
        raise ValueError(
            "No selected dependent variable passed one-way ANOVA validation: "
            + json.dumps(one_way_skipped, sort_keys=True)
        )
    if not difference_results:
        raise ValueError(
            "No selected dependent variable passed longitudinal validation: "
            + json.dumps(longitudinal_skipped, sort_keys=True)
        )

    one_way_dir = staging_dir / "one_way"
    longitudinal_dir = staging_dir / "longitudinal"
    one_way_dir.mkdir(parents=True)
    longitudinal_dir.mkdir(parents=True)

    (one_way_dir / "anova_report.html").write_text(
        generate_full_html_report(one_way_results),
        encoding="utf-8",
    )
    export_anova_to_csv(one_way_results, one_way_dir)
    export_anova_to_docx(one_way_results, one_way_dir)

    (longitudinal_dir / "difference_anova_report.html").write_text(
        generate_full_difference_html_report(difference_results, paired_results),
        encoding="utf-8",
    )
    export_difference_anova_to_csv(difference_results, paired_results, longitudinal_dir)
    export_difference_anova_to_docx(difference_results, paired_results, longitudinal_dir)

    output_hashes = {
        str(path.relative_to(staging_dir)): file_sha256(path)
        for path in sorted(staging_dir.rglob("*"))
        if path.is_file()
    }
    manifest = {
        "method": "analysis-engine pipeline long-format adapter",
        "input_csv": str(input_csv),
        "input_csv_sha256": input_hash,
        "counts": {
            "input_rows": int(len(long_df)),
            "input_respondents": int(long_df[RESPONDENT_ID].nunique()),
            "wide_rows": int(len(wide_df)),
            "waves": sorted(long_df[WAVE].unique().tolist()),
        },
        "selected_dvs": selected_dvs,
        "dv_counts": dv_audit,
        "one_way_completed_dvs": [item["dv"] for item in one_way_results],
        "one_way_skipped_dvs": one_way_skipped,
        "longitudinal_completed_dvs": [item["dv"] for item in difference_results],
        "longitudinal_skipped_dvs": longitudinal_skipped,
        "missing_wave_policy": {
            "minimum_available_waves": 2,
            "imputation": "same-wave mean after excluding respondents with fewer than two waves",
        },
        "outputs": output_hashes,
    }
    if file_sha256(input_csv) != input_hash:
        raise ValueError("Pipeline input changed while analysis was running.")
    (staging_dir / "analysis_manifest.json").write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8",
    )
    staging_dir.rename(output_dir)
    return manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run analysis-engine reports from pipeline analysis-ready long CSV."
    )
    parser.add_argument("--input-csv", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument(
        "--dv",
        dest="dvs",
        action="append",
        required=True,
        help="Dependent variable to analyze. Repeat for multiple variables.",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        manifest = run_pipeline_analysis(
            input_csv=args.input_csv,
            output_dir=args.output_dir,
            dvs=args.dvs,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
