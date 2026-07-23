import pandas as pd


def format_p(p: float, with_prefix: bool = True) -> str:
    """
    Format p-value in a readable way.
    
    Args: 
        p: p-value to format
        with_prefix: Whether to include the "p = " prefix
    Returns:    
        Formatted p-value string
    """
    if p < 0.001:
        val = "< 0.001"
    elif p < 0.01:
        val = "< 0.01"
    elif p < 0.05:
        val = "< 0.05"
    else:
        val = f"= {p:.3f} (ns)"
    return f"p {val}" if with_prefix else val
    
def interpret_eta_squared(eta: float) -> str:
    if eta >= 0.14:
        return "Large Effect"
    elif eta >= 0.06:
        return "Medium Effect"
    else:
        return "Small Effect"

def format_descriptive_table(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert raw group statistics into standardized reporting table.
    
    """
    result = pd.DataFrame()

    result["Cluster"] = df["cluster_label"]
    result["N"] = df["N"].astype(int)
    result["Mean"] = df["Mean"].round(2)
    result["Std. Deviation"] = df["SD"].round(2)
    result["Std. Error"] = df["SE"].round(2)
    
    return result

def format_year_means_table(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert raw pivot table (group x year means) into standardized reporting format.
    
    """

    result = df.copy().round(2)

    result.index.name = "Cluster"
    result = result.reset_index()

    return result


def format_posthoc_table(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert raw Tukey output into standardized analysis table.

    """

    result = pd.DataFrame()

    result["Group 1"] = df["A"]
    result["Group 2"] = df["B"]
    result["Mean Difference"] = df["diff"].round(2)   
    result["p (Tukey)"] = df["p_tukey"].apply(format_p)
    result["Effect size (Hedges’ g)"] = df["hedges"].round(2)
    result["Tukey_Statistic"] = df["T"].round(2)
    result["Std. Error"] = df["se"].round(3)

    return result


def format_p_star(p):
    """
    Convert p-value to significance stars for Tukey HSD heatmap
    """
    if p < 0.001:
        return "***"
    elif p < 0.01:
        return "**"
    elif p < 0.05:
        return "*"
    else:
        return "ns"


def format_cluster_change_summary(group_stats: pd.DataFrame) -> pd.DataFrame:
    """
    Format cluster-level mean changes for Difference ANOVA reporting.

    Mean changes represent the average of generated wave difference variables
    (e.g., Y1-Y0, Y2-Y0) within each cluster.
    """
    desc = format_descriptive_table(group_stats)

    return (
        desc[["Cluster", "N", "Mean"]]
        .rename(columns={"Mean": "Mean Change"})
        .copy()
    )

def get_report_css() -> str:
    return """
    <style>
    body {
        font-family: "Inter", Arial, sans-serif;
        font-size: 12pt;
        line-height: 1.5;
        margin: 40px;
        color: #000;
    }
    .anova-report {
        max-width: 850px;
        margin: auto;
    }
    .apa-table {
        border-collapse: collapse;
        margin: 16px 0;
        width: 100%;
        font-family: "Inter", Arial, sans-serif;
    }
    .apa-table th,
    .apa-table td {
        border: 1px solid #333;
        padding: 6px 10px;
        text-align: left;  
        vertical-align: top;
    }
    .apa-table th {
        font-weight: bold;  
        border-top: 2px solid #000;
        border-bottom: 1px solid #000;
    }
    .apa-table tr:last-child td {
        border-bottom: 2px solid #000;
    }
    h2, h3 {
        font-weight: bold;
        margin-top: 20px;
    }
    p {
        margin: 6px 0;
    }
    details {
        margin: 12px 0;
        border: 1px solid #e6e6e6;
        border-radius: 8px;
        background: #fafafa;
        overflow: hidden;
        padding: 10px 14px;
    }
    summary {
        font-size: 16px;
        font-weight: 600;
        padding: 10px 12px;
        cursor: pointer;    
    }
    summary:hover {
        background: #f0f4ff;
    }
    details[open] {
        border-color: #1a73e8;
        background: #ffffff;
    }
    details[open] summary {
        color: #1a73e8;
    }
    .wave-section {
        padding-bottom: 16px;
        margin: 16px 0;
        border-bottom: 2px solid #e6e6e6;
    }
    .wave-means-section,
    .comparison-section {
        margin-top: 20px;
        padding-top: 12px;
        padding-bottom: 12px;
        border-top: 2px solid #e6e6e6;
    }
    .report-section {
        margin-bottom: 30px;
        padding-bottom: 10px;
    }
    </style>
    """