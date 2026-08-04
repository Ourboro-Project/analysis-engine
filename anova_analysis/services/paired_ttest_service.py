import pandas as pd

from anova_analysis.modules.difference import find_wave_columns, fill_missing_wave_values, add_difference_variables
from anova_analysis.strategies.paired_ttest import run_paired_ttest

def run_paired_ttest_service(df:pd.DataFrame, dv_list:list[str]):
    """
    Run paired t-test analysis on longitudinal difference variables.

    Args:
        df:
            Input wide-format longitudinal dataframe.

        dv_list:
            List of dependent variables.

    Returns:
        list of dicts, one per DV, each containing:
        - dv: dependent variable name
        - paired_ttest_results:
            dict of {comparison: PairedTTestResult} 
            for each wave comparison.

        Example:
        {
            "dv": "happiness",
            "paired_ttest_results": {
                "Y1-Y0": PairedTTestResult(...),
                "Y2-Y0": PairedTTestResult(...),
                "Y2-Y1": PairedTTestResult(...)
            }
        }
    """
    results = []

    for dv in dv_list:

        analysis_df = df.copy()

        wave_columns = find_wave_columns(
            analysis_df,
            dv,
        )

        filled_df = fill_missing_wave_values(
            analysis_df,
            list(wave_columns.values()),
        )

        difference_variables = add_difference_variables(
            filled_df,
            dv,
            wave_columns,
        )

        paired_ttest_results = {}

        for diff_dv in difference_variables:

            result = run_paired_ttest(
                filled_df,
                diff_dv["column"],
                diff_dv["label"],
            )

            paired_ttest_results[
                diff_dv["label"]
            ] = result

        results.append(
            {
                "dv": dv,
                "paired_ttest_results": paired_ttest_results,
            }
        )

    return results
