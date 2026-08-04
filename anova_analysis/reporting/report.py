import base64
from io import BytesIO

import pandas as pd
import matplotlib.pyplot as plt

from anova_analysis.models import ANOVAResult, PairedTTestResult
from anova_analysis.reporting.plotter import plot_change_distribution
from anova_analysis.reporting.utils import format_p, interpret_eta_squared, format_posthoc_table, format_descriptive_table, format_year_means_table, format_cluster_change_summary, get_report_css


def generate_report(result: ANOVAResult) -> str:
        """
        Generate a console-friendly ANOVA report.

        This report includes all computed statistical results
        from the ANOVA analysis pipeline for debugging and validation purposes.
        """
        sig_text = (
            "statistically significant"
            if result.is_significant
            else "not statistically significant"
        )

        group_stats_text = (
             format_descriptive_table(result.group_stats)
             .to_string(index=False)
             )    
        
        result_text = f"""

One-Way ANOVA Report
==============================

- Descriptive Statistics
{group_stats_text}

- ANOVA Results
F({result.df_between}, {result.df_within}) = {result.F:.3f}
{format_p(result.p)}
Result: {sig_text} (alpha = {result.alpha})
"""

        # effect size, posthoc only if significant
        if result.is_significant:

            effect_text = (
                f"Eta² = {result.eta_squared:.4f} ({interpret_eta_squared(result.eta_squared)})"
                if result.eta_squared is not None
                else "eta_squared: not available"
            )

            posthoc_text = (
                 format_posthoc_table(result.posthoc_df)
                 .to_string(index=False)
            )

            result_text += f"""

- Effect Size (Eta Squared)
{effect_text}

* Note: Interpretation based on commonly used Cohen-style guidelines (0.01 small, 0.06 medium, 0.14 large).


- Post-hoc (Tukey HSD)
{posthoc_text}
"""     
        return result_text


def build_anova_summary_table(result: ANOVAResult) -> pd.DataFrame:

    return pd.DataFrame([
        {"Source": "Between Groups", "SS": round(result.SSB, 2), "df": result.df_between,
         "MS": round(result.MSB, 2), "F": round(result.F, 2), "p": format_p(result.p, with_prefix=False)},
        {"Source": "Within Groups",  "SS": round(result.SSW, 2), "df": result.df_within,
         "MS": round(result.MSW, 2), "F": "", "p": ""},
        {"Source": "Total",          "SS": round(result.SST, 2),
         "df": result.df_between + result.df_within, "MS": "", "F": "", "p": ""},
    ])


def generate_apa_report(result: ANOVAResult) -> str:
    """
    Generate an APA-style ANOVA report.
    """

    # Table 1: Descriptive stats 
    desc_df = format_descriptive_table(result.group_stats)
    dv_title = result.dv.replace("_", " ").title()

    table_wave_trend = f"""
Table 1 
Clusters and {dv_title} ANOVA

F = {result.F:.3f} (difference between groups)
{format_p(result.p)}

{desc_df.to_string(index=False)}
""".strip()
    
    # Table 2: ANOVA summary table
    anova_df = build_anova_summary_table(result).to_string(index=False)

    table_anova_summary = f"""
Table 2
ANOVA Summary Table

{anova_df}
""".strip()

    table_posthoc = None    # default to None if result is non-significant

    # Table 3: Post-hoc (only if significant)
    if result.is_significant and result.posthoc_df is not None:
        posthoc_df = format_posthoc_table(result.posthoc_df)

        posthoc_df = posthoc_df.drop(columns=["Tukey_Statistic", "Effect size (Hedges’ g)"], errors="ignore")
    
        table_posthoc = f"""
Table 3 
Post-hoc Comparisons (Tukey HSD)

{posthoc_df.to_string(index=False)}
""".strip()
        
    # APA-style summary text   
    eta_str = f", η² = {result.eta_squared:.3f}" if result.eta_squared else ""

    interpretation = f"""
A one-way ANOVA was conducted to examine differences in {dv_title} across groups.

Results indicated a {'statistically significant' if result.is_significant else 'non-significant'} effect of group on {dv_title}, 
F({result.df_between}, {result.df_within}) = {result.F:.2f}, {format_p(result.p)}{eta_str}.
""".strip()

    return "\n\n".join(
         block for block in [
              interpretation,
              table_wave_trend,
              table_anova_summary,
              table_posthoc if table_posthoc else None
         ] if block
    )


def generate_html_report(result: ANOVAResult) -> str:
    dv_title = result.dv.replace("_", " ").title()
    eta_str = f", Eta Squared = {result.eta_squared:.3f}" if result.eta_squared else ""
    wave_str = f" for {result.wave_label}" if result.wave_label else ""

    # interpretation text
    interpretation = (
        f"<p>A one-way ANOVA was conducted to examine differences in {dv_title} across groups{wave_str}.</p>"
        f"<p>Results indicated a "
        f"{'statistically significant' if result.is_significant else 'non-significant'} "
        f"effect of group on {dv_title}, "
        f"F({result.df_between}, {result.df_within}) = {result.F:.2f}, "
        f"{format_p(result.p)}{eta_str}.</p>"
    )

    # Table 2
    desc_html = format_descriptive_table(result.group_stats).to_html(index=False, classes="apa-table")
    table_descriptive = f"""
    <h3>Table 2. Clusters and {dv_title} ANOVA</h3>
    <p>{dv_title} Index Mean Values<br>
       F = {result.F:.3f} (difference between groups), {format_p(result.p)}</p>
    {desc_html}
    """

    # Table 3
    anova_html = build_anova_summary_table(result).to_html(index=False, classes="apa-table")
    table_summary = f"""
    <h3>Table 3. One-Way ANOVA Results</h3>
    {anova_html}
    """

    # Table 4
    table_posthoc = ""
    if result.is_significant and result.posthoc_df is not None:
        posthoc_df = format_posthoc_table(result.posthoc_df)
        posthoc_df = posthoc_df.drop(columns=["Tukey_Statistic", "Effect size (Hedges’ g)"], errors="ignore")
        posthoc_html = posthoc_df.to_html(index=False, classes="apa-table")
        table_posthoc = f"""
        <h3>Table 4. Post-hoc Comparisons (Tukey HSD)</h3>
        {posthoc_html}
        """

    return f"""
    <div class="anova-report">
        {interpretation}
        {table_descriptive}
        {table_summary}
        {table_posthoc}
    </div>
    """


def generate_full_html_report(anova_results: ANOVAResult) -> str:
    """
    Generate a full HTML report for all ANOVA results across waves and dependent variables.
    """
    html_reports = []

    # Create one HTML report section per dependent variable
    for item in anova_results:
        dv = item["dv"]
        dv_title = dv.replace("_", " ").title()

        # Table 1: mean trends across waves
        year_df = format_year_means_table(item["wave_means"])
        year_df.index.name = None
        year_df.columns.name = None
        wave_means_html = year_df.to_html(index=False, classes="apa-table")
        table_wave_trend = f"""
        <div class="wave-means-section">
            <h2>Overview Across Waves</h2>
            <h3>Table 1. {dv_title} Index Mean Trends by Wave</h3>
            {wave_means_html}
        </div>
        """

        wave_blocks = []
        for wave, r in item["by_wave"].items():
            wave_blocks.append(f"""
            <div class="wave-section">
                <h3>Wave: {wave}</h3>             
                <h3>ANOVA Summary</h3>
                {generate_html_report(r)}
            </div>
            """)

        html_reports.append(f"""
        <details>
            <summary>DV: {dv}</summary>
            {table_wave_trend}
            <h2>Detailed ANOVA Results by Wave</h2>
            {''.join(wave_blocks)}
        </details>
        """)

    full_html = f"""
<html>
<head>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<meta charset="UTF-8">
{get_report_css()}
</head>
<body>
<div class="anova-report">
<h2>One-Way ANOVA Report</h2>
{''.join(html_reports)}
</div>
</body>
</html>
"""
    return full_html


def generate_difference_html_report(result: ANOVAResult) -> str:
    """
    Generate HTML report for Difference ANOVA result.
    """

    eta_str = (
        f"η² = {result.eta_squared:.3f}"
        if result.eta_squared is not None
        else ""
    )

    cluster_summary_html = (
        format_cluster_change_summary(result.group_stats)
        .to_html(
            index=False,
            classes="apa-table"
        )
    )

    anova_result_html = f"""
    <p>
    <strong>F-statistic:</strong>
    F({result.df_between}, {result.df_within}) = {result.F:.3f}
    </p>

    <p>
    <strong>p-value:</strong>
    {format_p(result.p)}
    </p>

    <p>
    <strong>Effect Size:</strong>
    {eta_str}
    </p>
    """

    posthoc_html = ""

    if result.is_significant and result.posthoc_df is not None:

        posthoc_df = format_posthoc_table(
            result.posthoc_df
        ).drop(
            columns=[
                "Tukey_Statistic",
                "Effect size (Hedges’ g)"
            ],
            errors="ignore"
        )

        posthoc_html = f"""
        <h4>2.3 Post-hoc Comparisons (Tukey HSD)</h4>
        {posthoc_df.to_html(
            index=False,
            classes="apa-table"
        )}
        """


    return f"""
    <div class="anova-report">

        <h4>2.1 Cluster Change Summary</h4>
        {cluster_summary_html}

        <div class="report-section">
            <h4>2.2 ANOVA Results</h4>
            {anova_result_html}
        </div>

        <div class="report-section">
            {posthoc_html}
        </div>

    </div>
    """

def generate_paired_ttest_html_report(result: PairedTTestResult) -> str:
    paired_df = pd.DataFrame([
        {
            "Mean Change": round(result.mean_change, 3),
            "t": round(result.t, 3),
            "p": format_p(result.p)
        }
    ])

    return paired_df.to_html(
        index=False,
        classes="apa-table"
    )

def figure_to_html(fig):
    """
    Convert a matplotlib Figure into an HTML <img> tag.
    """
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=300, bbox_inches="tight")
    buffer.seek(0)

    image_base64 = base64.b64encode(buffer.read()).decode("utf-8")

    buffer.close()
    plt.close(fig)

    return f'<img src="data:image/png;base64,{image_base64}" style="max-width:100%; height:auto;">'


def generate_full_difference_html_report(difference_results, paired_results):

    difference_html_reports = []

    paired_result_map = {item["dv"]: item for item in paired_results}

    for item in difference_results:

        dv = item["dv"]
        dv_title = dv.replace("_", " ").title()

        paired_item = paired_result_map[dv]

        comparison_blocks = []

        for comparison, result in item["difference_results"].items():

            paired_result = (
                paired_item["paired_ttest_results"][comparison]
            )

            fig = plot_change_distribution(
                paired_result.individual_changes,
                paired_result.comparison,
                paired_result.mean_change
            )

            comparison_blocks.append(
                f"""
                <div class="comparison-section">

                    <h3>Comparison: {comparison}</h3>

                    <div class="report-section">
                        <h3>1. Overall Change (Paired t-test)</h3>
                        {generate_paired_ttest_html_report(paired_result)}
                    </div>

                    <div class="report-section">
                        <h4>Figure 1. Distribution of Individual Changes</h4>
                        {figure_to_html(fig)}
                    </div>

                    <div class="report-section">
                        <h3>2. Group Difference in Change (Difference ANOVA)</h3>
                        {generate_difference_html_report(result)}
                    </div>

                </div>
                """
            )


        difference_html_reports.append(
            f"""
            <details>

                <summary>
                Change Analysis: {dv_title}
                </summary>

                {''.join(comparison_blocks)}

            </details>
            """
        )

    full_difference_html = f"""
<html>
<head>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<meta charset="UTF-8">
{get_report_css()}
</head>
<body>
<div class="anova-report">
<h2>Change Analysis</h2>
{''.join(difference_html_reports)}
</div>
</body>
</html>
"""
    return full_difference_html
