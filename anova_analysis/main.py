import pandas as pd

from anova_analysis.utils.paths import get_base_dir
from anova_analysis.services.anova_service import run_anova_service, run_difference_anova_service 
from anova_analysis.reporting.report import generate_report, generate_apa_report, generate_full_html_report, generate_full_difference_html_report
from anova_analysis.reporting.exporter import export_anova_to_csv, export_anova_to_docx, export_difference_anova_to_csv, export_difference_anova_to_docx


def main():

    BASE_DIR = get_base_dir()
    OUTPUT_DIR = BASE_DIR / "outputs"
    OUTPUT_DIR.mkdir(exist_ok=True)

    # Temporary development/testing input
    df = pd.read_csv(BASE_DIR/"datasets"/"sample_anova_input.csv") 

    # Run ANOVA separately for each wave (Y0, Y1, Y2)
    anova_results = run_anova_service(
        df, 
        iv="cluster_label", 
        dv_list=["happiness", "down_payment"], 
        wave_col="wave")

    # Generate console reports for validation and debugging
    for item in anova_results:
        for wave, r in item["by_wave"].items():
            print(f"\nDV: {item['dv']} | Wave: {wave}")
            # Console-friendly summary report (for quick debugging)
            print(generate_report(r)) 
            # APA-style formatted report (for validation / paper formatting check)
            print("========== APA STYLE REPORT ==========\n")
            print(generate_apa_report(r))

    # HTML report (interactive preview output)
    html_report = generate_full_html_report(anova_results)
    with open(OUTPUT_DIR / "anova_report.html", "w", encoding="utf-8") as f:
        f.write(html_report)

    # CSV export 
    export_anova_to_csv(anova_results, OUTPUT_DIR)

    # Word(docx) export
    export_anova_to_docx(anova_results, OUTPUT_DIR)


    # Temporary development input for difference analysis validation
    diff_df = pd.read_csv(
    BASE_DIR/"datasets"/"sample_difference_input.csv", 
    na_values=[
        "",
        " ",
        "NA",
        "N/A",
        "na",
        "NULL",
        "null",
        "None",
        "NONE"
    ])

    difference_results = run_difference_anova_service(
        df=diff_df,
        iv="cluster_label",
        dv_list=["happiness", "home_satisfaction", "economic_resilience"]
    )
    
    # Generate console reports for difference ANOVA validation/debugging
    for item in difference_results:
        print("========== Difference ANOVA Results ==========\n")
        print(f"DV: {item['dv']}")

        for comparison_label, difference_result in item["difference_results"].items():
            print(f"\nComparison: {comparison_label}")
            print(generate_report(difference_result))

    # HTML report for difference ANOVA
    difference_html_report = generate_full_difference_html_report(difference_results)
    with open(OUTPUT_DIR / "difference_anova_report.html", "w", encoding="utf-8") as f:
        f.write(difference_html_report)

    # CSV export for difference ANOVA 
    export_difference_anova_to_csv(difference_results, OUTPUT_DIR)

    # Word(docx) export for difference ANOVA
    export_difference_anova_to_docx(difference_results, OUTPUT_DIR)