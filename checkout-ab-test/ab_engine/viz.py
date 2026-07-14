"""Module for generating experiment visualizations.

Provides two plot functions that return ``matplotlib.figure.Figure`` objects
so callers can render them in Streamlit, Jupyter, or any other context.
No ``plt.show()`` calls — the caller decides how to display.
"""

import matplotlib
matplotlib.use("Agg")
# pyrefly: ignore [missing-import]
import matplotlib.pyplot as plt
# pyrefly: ignore [missing-import]
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
# pyrefly: ignore [missing-import]
import seaborn as sns


# ---------------------------------------------------------------------------
# Colour palette & style constants
# ---------------------------------------------------------------------------
_CONTROL_COLOR = "#4C72B0"
_VARIANT_COLOR = "#DD8452"
_CI_ALPHA = 0.18  # transparency for CI shading


def plot_distributions(
    control_data: pd.Series,
    variant_data: pd.Series,
    metric_name: str = "Metric",
    metric_type: str = "continuous",
) -> plt.Figure:
    """Visualize metric distribution or rates for control vs variant.

    Features:
    - If continuous: Overlapping KDE + histogram with mean lines and shaded 95% CI.
    - If binary: Bar chart of proportions with 95% CI error bars.

    Parameters
    ----------
    control_data : pd.Series
        Observed values for the control group.
    variant_data : pd.Series
        Observed values for the variant (treatment) group.
    metric_name : str, default "Metric"
        A human-readable label for the x-axis or title.
    metric_type : str, default "continuous"
        The type of the metric: 'binary' or 'continuous'.

    Returns
    -------
    matplotlib.figure.Figure
        The completed figure (caller renders it).
    """
    control_data = control_data.dropna()
    variant_data = variant_data.dropna()

    fig, ax = plt.subplots(figsize=(10, 5.5))

    ctrl_mean = control_data.mean()
    var_mean = variant_data.mean()

    if metric_type == "binary":
        # --- Binary: Bar chart with 95% CI error bars ---
        ctrl_n = len(control_data)
        var_n = len(variant_data)
        
        # 95% CI margin of error (1.96 * standard error of proportion)
        ctrl_me = 1.96 * np.sqrt(ctrl_mean * (1 - ctrl_mean) / ctrl_n)
        var_me = 1.96 * np.sqrt(var_mean * (1 - var_mean) / var_n)
        
        bars = ax.bar(
            ["Control", "Variant"],
            [ctrl_mean, var_mean],
            color=[_CONTROL_COLOR, _VARIANT_COLOR],
            yerr=[ctrl_me, var_me],
            capsize=8,
            alpha=0.8,
            edgecolor="none"
        )
        
        # Label bars with percentages
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.2%}",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),  # 3 points vertical offset
                textcoords="offset points",
                ha="center", va="bottom", fontweight="bold"
            )
            
        ax.set_ylabel("Conversion Rate", fontsize=12)
        ax.yaxis.set_major_formatter(mticker.PercentFormatter(xmax=1.0))
        ax.set_title(
            f"{metric_name} Conversion Rate: Control vs Variant",
            fontsize=14,
            fontweight="bold",
        )

    else:
        # --- Continuous: KDE + Histogram ---
        sns.histplot(
            control_data, kde=True, stat="density",
            color=_CONTROL_COLOR, label="Control",
            alpha=0.35, edgecolor="none", ax=ax,
        )
        sns.histplot(
            variant_data, kde=True, stat="density",
            color=_VARIANT_COLOR, label="Variant",
            alpha=0.35, edgecolor="none", ax=ax,
        )

        ax.axvline(
            ctrl_mean, color=_CONTROL_COLOR, linestyle="--",
            linewidth=1.8, label=f"Control mean = {ctrl_mean:.4g}"
        )
        ax.axvline(
            var_mean, color=_VARIANT_COLOR, linestyle="--",
            linewidth=1.8, label=f"Variant mean = {var_mean:.4g}"
        )

        for series, color in [
            (control_data, _CONTROL_COLOR),
            (variant_data, _VARIANT_COLOR),
        ]:
            mean = series.mean()
            sem = series.std(ddof=1) / np.sqrt(len(series))
            ci_low = mean - 1.96 * sem
            ci_high = mean + 1.96 * sem
            ax.axvspan(ci_low, ci_high, color=color, alpha=_CI_ALPHA)

        ax.set_xlabel(metric_name, fontsize=12)
        ax.set_ylabel("Density", fontsize=12)
        ax.set_title(
            f"Distribution of {metric_name}: Control vs Variant",
            fontsize=14, fontweight="bold"
        )
        ax.legend(frameon=True, fontsize=10, loc="best")

    sns.despine(ax=ax)
    fig.tight_layout()

    return fig


def plot_sample_size_sensitivity(
    sensitivity_df: pd.DataFrame,
    mde_col: str = "mde",
    n_col: str = "required_n_per_group",
) -> plt.Figure:
    """Line chart of required sample size (N per group) vs MDE.

    Parameters
    ----------
    sensitivity_df : pd.DataFrame
        A DataFrame with at least two columns: one for MDE values and one for
        the required sample size.  By default these are ``mde`` and
        ``required_n_per_group`` (the output of
        :func:`ab_engine.sample_size.sensitivity_table`), but you can
        override the names with *mde_col* and *n_col*.
    mde_col : str, default "mde"
        Name of the column containing MDE values.
    n_col : str, default "required_n_per_group"
        Name of the column containing the required sample sizes.

    Returns
    -------
    matplotlib.figure.Figure
        The completed figure (caller renders it).

    Raises
    ------
    ValueError
        If the expected columns are missing from *sensitivity_df*.
    """
    required_cols = {mde_col, n_col}
    missing = required_cols - set(sensitivity_df.columns)
    if missing:
        raise ValueError(
            f"sensitivity_df is missing required columns: {missing}. "
            f"Expected columns '{mde_col}' and '{n_col}'."
        )

    df = sensitivity_df.sort_values(mde_col).reset_index(drop=True)

    fig, ax = plt.subplots(figsize=(10, 5.5))

    # --- line + markers ----------------------------------------------------
    ax.plot(
        df[mde_col],
        df[n_col],
        marker="o",
        markersize=7,
        linewidth=2.2,
        color=_CONTROL_COLOR,
        markerfacecolor="white",
        markeredgewidth=2,
        markeredgecolor=_CONTROL_COLOR,
    )

    # --- annotate each point with its N value ------------------------------
    for _, row in df.iterrows():
        ax.annotate(
            f'{int(row[n_col]):,}',
            xy=(row[mde_col], row[n_col]),
            textcoords="offset points",
            xytext=(0, 12),
            ha="center",
            fontsize=9,
            color=_CONTROL_COLOR,
            fontweight="bold",
        )

    # --- cosmetics ---------------------------------------------------------
    ax.set_xlabel("Minimum Detectable Effect (MDE)", fontsize=12)
    ax.set_ylabel("Required N per Group", fontsize=12)
    ax.set_title(
        "Sample Size Sensitivity: Required N vs MDE",
        fontsize=14,
        fontweight="bold",
    )

    # Format y-axis with commas for readability
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))

    # Format x-axis as percentages if values look like proportions (< 1)
    if df[mde_col].max() < 1.0:
        ax.xaxis.set_major_formatter(mticker.PercentFormatter(xmax=1.0, decimals=0))

    ax.grid(axis="y", linestyle="--", alpha=0.4)
    sns.despine(ax=ax)
    fig.tight_layout()

    return fig

