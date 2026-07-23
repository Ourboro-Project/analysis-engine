from io import BytesIO
import os

import matplotlib.pyplot as plt
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt

from anova_analysis.reporting.plotter import plot_mean_trend, plot_group_means, plot_tukey_heatmap, plot_change_distribution
from anova_analysis.reporting.report import build_anova_summary_table
from anova_analysis.reporting.utils import format_descriptive_table, format_p, format_posthoc_table, format_cluster_change_summary


def export_anova_to_csv(anova_results, output_dir):
    """
    Export ANOVA results into CSV files (one file per DV).
    """

    os.makedirs(output_dir, exist_ok=True)

    for item in anova_results:
        dv = item["dv"]
        sections = []

        # Table 1: Wave Mean Trends
        wave_means = item["wave_means"].copy().reset_index()
        wave_means.insert(0, "Section", "Table 1 - Wave Mean Trends")
        sections.append(wave_means)

        # Table 2-4: Per Wave
        for wave, result in item["by_wave"].items():
        
            # Group stats
            group_stats = format_descriptive_table(result.group_stats).copy()
            group_stats.rename(columns={"Std. Error": "Std. Error (Group Stats)"}, inplace=True)
            group_stats.insert(0, "Section", f"{wave} - Group Statistics")
            sections.append(group_stats)

            # ANOVA summary
            anova_summary = build_anova_summary_table(result).copy()
            anova_summary.insert(0, "Section", f"{wave} - ANOVA Summary")
            sections.append(anova_summary)

            # Post-hoc (if exists)
            if result.is_significant and result.posthoc_df is not None:
                posthoc = format_posthoc_table(result.posthoc_df).copy()

                posthoc = posthoc.drop(
                    columns=[
                        "Tukey_Statistic",
                        "Effect size (Hedges’ g)"
                    ],
                    errors="ignore"
                )

                posthoc.rename(columns={
                    "Std. Error": "Std. Error (Post-hoc)"
                }, inplace=True)

                posthoc.insert(
                        0,
                        "Section",
                        f"{wave} - Post-hoc"
                    )

                sections.append(posthoc)

        final_df = pd.concat(
            sections,
            ignore_index=True,
            sort=False
        )

        file_path = os.path.join(output_dir, f"{dv}.csv")
        final_df.to_csv(file_path, index=False)

        print(f"Saved CSV: {file_path}")


def export_difference_anova_to_csv(difference_results, paired_ttest_results, output_dir):
    """
    Export Difference ANOVA results into CSV files (one file per DV).
    """
    os.makedirs(output_dir, exist_ok=True)

    paired_ttest_result_map = {item["dv"]: item for item in paired_ttest_results}

    for item in difference_results:

        dv = item["dv"]
        paired_ttest_item = paired_ttest_result_map[dv]
        sections = []

        for comparison, result in item["difference_results"].items():

            # Paired t-test results
            paired_ttest_result = paired_ttest_item["paired_ttest_results"][comparison]
            paired_ttest_df = pd.DataFrame([
                {
                    "Section": f"{comparison} - Overall Change (Paired t-test)",
                    "Overall Mean Change": round(paired_ttest_result.mean_change,2),
                    "t": round(paired_ttest_result.t,3),
                    "p": format_p(paired_ttest_result.p, with_prefix=False)
                }
            ])
            sections.append(paired_ttest_df)

            # Cluster mean change summary
            cluster_summary = format_cluster_change_summary(result.group_stats).copy()
            cluster_summary.rename(columns={"Mean Change": "Cluster Mean Change"}, inplace=True)
            cluster_summary.insert(0, "Section", f"{comparison} - Cluster Change Summary")
            sections.append(cluster_summary)

            # ANOVA result summary
            anova_summary = build_anova_summary_table(result).copy()
            anova_summary.insert(0, "Section", f"{comparison} - ANOVA Results")
            sections.append(anova_summary)

            # Posthoc
            if result.is_significant and result.posthoc_df is not None:

                posthoc = format_posthoc_table(result.posthoc_df).copy()
                posthoc = posthoc.drop(columns=["Tukey_Statistic", "Effect size (Hedges’ g)"], errors="ignore")
                posthoc.insert( 0, "Section", f"{comparison} - Post-hoc")
                sections.append(posthoc)

        final_df = pd.concat(sections, ignore_index=True, sort=False)

        file_path = os.path.join(output_dir,f"{dv}_difference_anova.csv")
        final_df.to_csv(file_path, index=False)

        print(f"Saved CSV: {file_path}")


def df_to_word_table(doc, df):
    """
    Convert DataFrame to Word table
    """
    table = doc.add_table(rows=1, cols=len(df.columns))
    table.style = "Table Grid"

    # header
    for i, col in enumerate(df.columns):
        table.rows[0].cells[i].text = str(col)

    # rows
    for _, row in df.iterrows():
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = "" if pd.isna(val) else str(val)


def add_spacing(doc, pt=12):
    """
    Add vertical space in Word document.
    """
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(pt)


def add_figure_to_doc(doc, fig, width=6):
    """
    Add a matplotlib figure to a Word document.
    """
    if fig is None:
        return

    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=300)
    buf.seek(0)

    doc.add_picture(buf, width=Inches(width))
    buf.close()
    plt.close(fig)

def export_anova_to_docx(anova_results, output_dir):
    """
    Export ANOVA results into a Word report (one file per DV).
    """
    os.makedirs(output_dir, exist_ok=True)

    for item in anova_results:
        dv = item["dv"]
        dv_title = dv.replace("_", " ").title()

        doc = Document()

        doc.add_heading(f"One-Way ANOVA Report: {dv_title}", level=1)
        add_spacing(doc, 12)

        doc.add_heading("Overview Across Waves", level=1)

        doc.add_heading(f"Table 1. {dv_title} Index Mean Trends by Wave", level=2)
        wave_means = item["wave_means"].copy().reset_index()
        wave_means = wave_means.round(2)
        df_to_word_table(doc, wave_means)
        add_spacing(doc, 12)
        
        fig = plot_mean_trend(item["wave_means"], dv=item["dv"])
        add_figure_to_doc(doc, fig)
        add_spacing(doc, 18)

        doc.add_heading(f"Detailed ANOVA Results by Wave", level=1)

        for wave, result in item["by_wave"].items():
            doc.add_heading(f"Wave: {wave}", level=2)
            doc.add_heading(f"ANOVA Summary", level=2)

            eta_str = (
                f", Eta Squared = {result.eta_squared:.3f}"
                if result.eta_squared is not None
                else ""
            )
            doc.add_paragraph(
                f"A one-way ANOVA was conducted to examine differences in {dv_title} across groups for {wave}."
            )
            doc.add_paragraph(
                f"Results indicated a "
                f"{'statistically significant' if result.is_significant else 'non-significant'} "
                f"effect of group on {dv_title}, "
                f"F({result.df_between}, {result.df_within}) = {result.F:.2f}, "
                f"{format_p(result.p)}{eta_str}."
            )

            add_spacing(doc, 12)

            # Group Statistics
            doc.add_heading(f"Table 2. Clusters and {dv_title} ANOVA", level=2)

            doc.add_paragraph(
                f"{dv_title} Index Mean Values\n"
                f"F = {result.F:.2f} (difference between groups), {format_p(result.p)}"
            )

 
            group_stats = format_descriptive_table(result.group_stats).copy()
            group_stats.rename(
                columns={"Std. Error": "Std. Error (Group Stats)"},
                inplace=True
            )
            df_to_word_table(doc, group_stats)

            add_spacing(doc, 12)
            fig = plot_group_means(result, iv="cluster_label")
            add_figure_to_doc(doc, fig)
            add_spacing(doc, 12)

            # ANOVA Summary
            doc.add_heading(f"Table 3. One-Way ANOVA Results", level=2)

            anova_summary = build_anova_summary_table(result).copy()
            df_to_word_table(doc, anova_summary)

            add_spacing(doc, 12)

            # POSTHOC
            if result.is_significant and result.posthoc_df is not None:

                doc.add_heading(f"Table 4. Post-hoc Comparisons (Tukey HSD)", level=2)

                posthoc = format_posthoc_table(result.posthoc_df).copy()

                posthoc = posthoc.drop(
                    columns=[
                        "Tukey_Statistic",
                        "Effect size (Hedges’ g)"
                    ],
                    errors="ignore"
                )

                posthoc.rename(
                    columns={"Std. Error": "Std. Error (Post-hoc)"},
                    inplace=True
                )

                df_to_word_table(doc, posthoc)

                add_spacing(doc, 12)
                fig = plot_tukey_heatmap(result)
                add_figure_to_doc(doc, fig)

            add_spacing(doc, 18)


        file_path = os.path.join(output_dir, f"{dv}.docx")
        doc.save(file_path)

        print(f"Saved DOCX: {file_path}")


def export_difference_anova_to_docx(difference_results, paired_ttest_results, output_dir):
    """
    Export Difference ANOVA results into Word reports (one file per DV).
    """
    os.makedirs(output_dir, exist_ok=True)

    paired_ttest_result_map = {item["dv"]: item for item in paired_ttest_results}

    for item in difference_results:

        dv = item["dv"]
        dv_title = dv.replace("_", " ").title()
        paired_ttest_item = paired_ttest_result_map[dv]

        doc = Document()

        doc.add_heading(f"Change Analysis: {dv_title}", level=1)
        add_spacing(doc, 12)

        for comparison, result in item["difference_results"].items():

            doc.add_heading(f"Comparison: {comparison}", level=2)

            # Overall Change (Paired t-test)
            paired_ttest_result = (paired_ttest_item["paired_ttest_results"][comparison])
            doc.add_heading("1. Overall Change (Paired t-test)", level=2)
            paired_ttest_df = pd.DataFrame([
                {
                    "Mean Change": round(paired_ttest_result.mean_change,3),
                    "t": round(paired_ttest_result.t,3),
                    "p": format_p(paired_ttest_result.p, with_prefix=False)
                }
            ])
            df_to_word_table(doc, paired_ttest_df)
            add_spacing(doc, 12)

            # Individual change distribution visualization
            doc.add_heading(
                f"Figure 1. Distribution of Individual Changes", level=3
            )
            fig = plot_change_distribution(
                paired_ttest_result.individual_changes,
                paired_ttest_result.comparison,
                paired_ttest_result.mean_change
                )
            add_figure_to_doc(doc, fig, width=5.5)
            add_spacing(doc, 12)

            # Cluster Change Summary
            doc.add_heading("2. Group Difference in Change (Difference ANOVA)", level=2)
            doc.add_heading("2.1 Cluster Change Summary", level=3)
            cluster_summary = format_cluster_change_summary(result.group_stats)
            df_to_word_table(doc, cluster_summary)
            add_spacing(doc, 12)

            # ANOVA Results
            doc.add_heading("2.2 ANOVA Results", level=3)
            anova_lines = [
                f"F({result.df_between}, {result.df_within}) = {result.F:.3f}",
                format_p(result.p)
            ]

            if result.eta_squared is not None:
                anova_lines.append(
                    f"η² = {result.eta_squared:.3f}"
                )

            doc.add_paragraph("\n".join(anova_lines))
            add_spacing(doc, 12)

            # Post-hoc
            if result.is_significant and result.posthoc_df is not None:

                doc.add_heading("2.3 Post-hoc Comparisons (Tukey HSD)", level=3)

                posthoc = format_posthoc_table(result.posthoc_df).copy()
                posthoc = posthoc.drop(
                    columns=[
                        "Tukey_Statistic",
                        "Effect size (Hedges’ g)"
                    ],
                    errors="ignore"
                )

                df_to_word_table(doc, posthoc)
                add_spacing(doc, 12)

            add_spacing(doc, 18)

        file_path = os.path.join(output_dir, f"{dv}_difference_anova.docx")
        doc.save(file_path)
        print(f"Saved DOCX: {file_path}")