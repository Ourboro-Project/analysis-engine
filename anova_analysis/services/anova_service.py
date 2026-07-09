import pandas as pd

from anova_analysis.modules.difference import find_wave_columns, fill_missing_wave_values, add_difference_variables
from anova_analysis.strategies.one_way import run_anova


def run_anova_service(df, iv, dv_list, wave_col):
    """
    Run One-Way ANOVA for multiple dependent variables across each wave.

    Args:
        df: input dataset containing IV, DV(s), and wave column
        iv: independent variable (clustering variable)
        dv_list: list of dependent variables to analyze
        wave_col: survey wave/time indicator

    Returns:
        list of dicts, one per DV, each containing:
        - dv: dependent variable name
        - wave_means: summary of per-wave means across all waves (DataFrame)
        - by_wave: dict of {wave: ANOVAResult} for each wave
    """
    # split into per-wave subsets before run_anova, so validated here
    if wave_col not in df.columns:
        raise ValueError(f"wave_col '{wave_col}' not found in DataFrame")
    
    results = []
    waves = sorted(df[wave_col].unique())

    for dv in dv_list:

        wave_results = {}
        for wave in waves:
            wave_df = df[df[wave_col] == wave]
            r = run_anova(wave_df, iv, dv)
            r.wave_label = wave
            wave_results[wave] = r

        wave_means = pd.DataFrame(
            {wave: r.group_stats.set_index(iv)["Mean"]
             for wave, r in wave_results.items()
             }).round(4)

        results.append({
            "dv": dv,
            "wave_means": wave_means,
            "by_wave": wave_results  # {"Y0": ANOVAResult, "Y1": ..., "Y2": ...}
        })

    return results


def run_difference_anova_service(df, iv, dv_list):
    """
    Run ANOVA on difference variables generated from wave comparisons.

    Args:
        df: input dataframe
        iv: independent variable column name
        dv_list: list of dependent variables

    Returns:
        list of dicts, one per DV, each containing:
        - dv: dependent variable name
        - difference_results: dict of {comparison: ANOVAResult} for each wave comparison
          (e.g., {"Y1-Y0": ANOVAResult, "Y2-Y0": ANOVAResult})
    """

    results = []

    for dv in dv_list:

        analysis_df = df.copy()

        wave_columns = find_wave_columns(analysis_df, dv)

        filled_df = fill_missing_wave_values(
            analysis_df,
            list(wave_columns.values())
        )

        difference_variables = add_difference_variables(
            analysis_df,
            dv,
            wave_columns
        )

        difference_results = {}

        for diff_dv in difference_variables:
     
            result = run_anova(
                filled_df,
                iv,
                diff_dv["column"]
            )
            difference_results[diff_dv["label"]] = result

        results.append({
        "dv": dv,
        "difference_results": difference_results # {"Y1-Y0": ANOVAResult, "Y2-Y0": ..., "Y2-Y1": ...}
        })

    return results