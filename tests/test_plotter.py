import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from anova_analysis.models import ANOVAResult
from anova_analysis.reporting.plotter import (
    plot_group_means,
    plot_mean_trend,
    plot_tukey_heatmap,
    plot_change_distribution
)


def make_result(*, posthoc_df: pd.DataFrame | None = None) -> ANOVAResult:
    return ANOVAResult(
        group_stats=pd.DataFrame({
            "cluster_label": ["Cluster A", "Cluster B", "Cluster C"],
            "N": [10, 11, 12],
            "Mean": [1.0, 2.0, 3.0],
            "SD": [0.5, 0.6, 0.7],
            "SE": [0.16, 0.18, 0.20],
        }),
        dv="life_happiness",
        SSB=10.0,
        SSW=20.0,
        SST=30.0,
        df_between=2,
        df_within=30,
        MSB=5.0,
        MSW=0.67,
        F=7.5,
        p=0.002,
        wave_label="Y2",
        posthoc_df=posthoc_df,
    )


def test_plot_group_means_returns_labeled_figure() -> None:
    figure = plot_group_means(make_result(), iv="cluster_label")

    assert isinstance(figure, plt.Figure)
    assert figure.axes[0].get_title() == "Life Happiness by Cluster - (Wave Y2)"
    assert figure.axes[0].get_ylabel() == "Life Happiness (Mean)"
    assert len(figure.axes[0].patches) == 3
    plt.close(figure)


def test_plot_mean_trend_returns_one_line_per_cluster() -> None:
    wave_means = pd.DataFrame(
        {
            "Y0": [1.0, 2.0],
            "Y1": [1.5, 2.5],
            "Y2": [2.0, 3.0],
        },
        index=["Cluster A", "Cluster B"],
    )

    figure = plot_mean_trend(wave_means, dv="life_happiness")

    assert isinstance(figure, plt.Figure)
    assert len(figure.axes[0].lines) == 2
    assert [tick.get_text() for tick in figure.axes[0].get_xticklabels()] == [
        "Y0",
        "Y1",
        "Y2",
    ]
    plt.close(figure)


def test_plot_tukey_heatmap_returns_none_without_posthoc_results() -> None:
    assert plot_tukey_heatmap(make_result(posthoc_df=None)) is None


def test_plot_tukey_heatmap_returns_annotated_figure() -> None:
    posthoc = pd.DataFrame({
        "A": ["Cluster A", "Cluster A", "Cluster B"],
        "B": ["Cluster B", "Cluster C", "Cluster C"],
        "diff": [1.0, 2.0, 1.0],
        "p_tukey": [0.04, 0.001, 0.20],
    })

    figure = plot_tukey_heatmap(make_result(posthoc_df=posthoc))

    assert isinstance(figure, plt.Figure)
    assert figure.axes[0].get_title() == (
        "Life Happiness Tukey HSD Post-hoc - (Wave Y2)"
    )
    assert len(figure.axes[0].get_xticklabels()) == 3
    plt.close(figure)


def test_plot_change_distribution_returns_histogram_figure() -> None:
    changes = pd.Series([-1.0, -0.5, 0.2, 0.8, 1.5])

    figure = plot_change_distribution(
        changes,
        comparison="Y1-Y0",
        mean_change=0.2
    )

    assert isinstance(figure, plt.Figure)
    assert figure.axes[0].get_title() == (
        "Individual Change Distribution (Y1-Y0)"
    )
    assert len(figure.axes[0].patches) > 0
    assert len(figure.axes[0].lines) == 2

    plt.close(figure)