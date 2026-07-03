from pathlib import Path

import pandas as pd

from anova_analysis.services.anova_service import run_anova_service 
from anova_analysis.reporting.report import generate_report, generate_apa_report, generate_full_html_report
from anova_analysis.reporting.exporter import export_anova_to_csv, export_anova_to_docx


def main():

    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    OUTPUT_DIR = BASE_DIR / "outputs"
    OUTPUT_DIR.mkdir(exist_ok=True)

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


if __name__ == "__main__":
    main()