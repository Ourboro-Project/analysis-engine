import pandas as pd

from anova_analysis.models import ANOVAResult
from anova_analysis.reporting.utils import format_p, interpret_eta_squared, format_posthoc_table, format_descriptive_table, format_year_means_table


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
<style>
body {{
    font-family: "Inter", Arial, sans-serif;
    font-size: 12pt;
    line-height: 1.5;
    margin: 40px;
    color: #000;
}}
.anova-report {{
    max-width: 850px;
    margin: auto;
}}
.apa-table {{
    border-collapse: collapse;
    margin: 16px 0;
    width: 100%;
    font-family: "Inter", Arial, sans-serif;
}}
.apa-table th,
.apa-table td {{
    border: 1px solid #333;
    padding: 6px 10px;
    text-align: left;  
    vertical-align: top;
}}
.apa-table th {{
    font-weight: bold;  
    border-top: 2px solid #000;
    border-bottom: 1px solid #000;
}}
.apa-table tr:last-child td {{
    border-bottom: 2px solid #000;
}}
h2, h3 {{
    font-weight: bold;
    margin-top: 20px;
}}
p {{
    margin: 6px 0;
}}
details {{
    margin: 12px 0;
    border: 1px solid #e6e6e6;
    border-radius: 8px;
    background: #fafafa;
    overflow: hidden;
    padding: 10px 14px;
}}
summary {{
    font-size: 16px;
    font-weight: 600;
    padding: 10px 12px;
    cursor: pointer;    
}}
summary:hover {{
    background: #f0f4ff;
}}
details[open] {{
    border-color: #1a73e8;
    background: #ffffff;
}}
details[open] summary {{
    color: #1a73e8;
}}
.wave-section {{
    padding-bottom: 16px;
    margin: 16px 0;
    border-bottom: 2px solid #e6e6e6;
}}
.wave-means-section {{
    margin-top: 20px;
    padding-top: 12px;
    padding-bottom: 12px;
    border-top: 2px solid #e6e6e6;
}}
</style>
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