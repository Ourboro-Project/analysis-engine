import re
import pandas as pd


def find_wave_columns(df: pd.DataFrame, dv: str) -> dict[int, str]:
    """
    Find wave columns for a dependent variable.

    Expected input columns:
        {dv}_y0, {dv}_y1, {dv}_y2, ...

    Args:
        df: input dataframe
        dv: dependent variable name

    Returns:
        Dictionary mapping wave number to dataframe column name.
        Example:
        {
            0: "happiness_y0",
            1: "happiness_y1",
            2: "happiness_y2"
        }
    """

    pattern = re.compile(
        rf"^{re.escape(dv)}_[yY](\d+)$"
    )

    wave_columns = {}

    for col in df.columns:
        match = pattern.match(col)

        if match:
            # group(1) captures only the wave number from the regex
            wave_number = int(match.group(1))

            # Map wave number to actual dataframe column
            wave_columns[wave_number] = col

    if len(wave_columns) < 2:
        raise ValueError(
            f"At least two waves are required for difference calculation: '{dv}'"
        )

    return wave_columns


def fill_missing_wave_values(df: pd.DataFrame, wave_columns: list[str]) -> pd.DataFrame:
    """
    Handle missing wave values for longitudinal analysis.

    - Participants with fewer than two available wave values are excluded.
    - Missing values are replaced using the mean of the same wave variable from other participants' available responses.

    Args:
        df: input dataframe
        wave_columns: list of wave column names for one dependent variable

    Returns:
        Dataframe with missing values filled
    """

    # Extract only the current DV's wave columns
    wave_df = df[wave_columns]

    # Count available (non-missing) responses per respondent
    available_counts = wave_df.notna().sum(axis=1)

    # Exclude respondents with fewer than 2 available waves
    df = df[available_counts >= 2].copy()
    
    # Fill missing values using column-wise mean (other participants' responses)
    for col in wave_columns:
        col_mean = df[col].mean()  # mean of available responses for this wave
        df[col] = df[col].fillna(col_mean)

    return df


def add_difference_variables(df: pd.DataFrame, dv: str, wave_columns: dict[int, str]) -> list[dict[str, str]]:
    """
    Create difference variables for all wave comparisons of a dependent variable.

    Args:
        df: input dataframe
        dv: dependent variable name
        wave_columns: mapping of wave numbers to dataframe column names

    Returns:
        List of dictionaries containing generated difference column names
        and comparison labels.
        Example:
        [
            {"column": "happiness_diff_y1_y0", "label": "Y1-Y0"},
            {"column": "happiness_diff_y2_y0", "label": "Y2-Y0"},
            {"column": "happiness_diff_y2_y1", "label": "Y2-Y1"}
        ]
    """

    waves = sorted(wave_columns.keys())

    difference_variables = []

    for i in range(len(waves)):
        for j in range(i):
            later_wave = waves[i]
            earlier_wave = waves[j]

            later_col = wave_columns[later_wave]
            earlier_col = wave_columns[earlier_wave]

            diff_col = (
                f"{dv}_diff_y{later_wave}_y{earlier_wave}"
            )

            # Calculate later wave value - earlier wave value
            df[diff_col] = (
                df[later_col] -
                df[earlier_col]
            )

            difference_variables.append(
                {
                    "column": diff_col,
                    "label": f"Y{later_wave}-Y{earlier_wave}"
                }
            )

    return difference_variables