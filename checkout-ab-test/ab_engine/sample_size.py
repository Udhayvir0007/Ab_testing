"""Module for sample size calculations and statistical power analysis.

Provides pure functions for computing the required sample size per group
and for generating sensitivity tables across a range of minimum detectable
effects (MDEs).  All calculations use ``statsmodels.stats.power`` under
the hood — no Streamlit or print statements.
"""

import math
from typing import List, Optional

import numpy as np
import pandas as pd
# pyrefly: ignore [missing-import]
from statsmodels.stats.power import NormalIndPower


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _cohens_h(p1: float, p2: float) -> float:
    """Compute Cohen's h effect size for two proportions.

    Parameters
    ----------
    p1 : float
        Proportion in the first group (e.g. control).
    p2 : float
        Proportion in the second group (e.g. treatment).

    Returns
    -------
    float
        The absolute value of Cohen's h.
    """
    return abs(2.0 * math.asin(math.sqrt(p1)) - 2.0 * math.asin(math.sqrt(p2)))


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def required_sample_size(
    baseline_rate: float,
    mde: float,
    alpha: float = 0.05,
    power: float = 0.80,
    relative: bool = True,
) -> dict:
    """Calculate the required sample size per group for a two-proportion z-test.

    Uses Cohen's h effect size with ``statsmodels.stats.power.NormalIndPower``
    to solve for the sample size that achieves the requested statistical power.

    Parameters
    ----------
    baseline_rate : float
        The expected conversion rate of the control group (e.g. 0.10 for 10 %).
    mde : float
        Minimum Detectable Effect.  Interpreted as a *relative* lift when
        ``relative=True`` (e.g. 0.05 means a 5 % relative increase), or as an
        *absolute* difference when ``relative=False``.
    alpha : float, default 0.05
        Significance level (Type I error rate) for a two-sided test.
    power : float, default 0.80
        Desired statistical power (1 − Type II error rate).
    relative : bool, default True
        If ``True``, ``mde`` is treated as a relative change on top of the
        baseline rate.  If ``False``, ``mde`` is the raw absolute difference.

    Returns
    -------
    dict
        A dictionary with the following keys:

        - ``required_n_per_group`` (int): Sample size needed per variant.
        - ``baseline_rate`` (float): Echo of the input baseline rate.
        - ``mde`` (float): Echo of the input MDE.
        - ``alpha`` (float): Echo of the input alpha.
        - ``power`` (float): Echo of the input power.

    Raises
    ------
    ValueError
        If ``baseline_rate`` is not in (0, 1), ``mde`` is non-positive, or the
        resulting treatment rate falls outside (0, 1).

    Examples
    --------
    >>> result = required_sample_size(baseline_rate=0.10, mde=0.05)
    >>> result["required_n_per_group"]  # doctest: +SKIP
    25270
    """
    # ---- input validation ---------------------------------------------------
    if not (0.0 < baseline_rate < 1.0):
        raise ValueError(
            f"baseline_rate must be in (0, 1), got {baseline_rate}"
        )
    if mde <= 0:
        raise ValueError(f"mde must be positive, got {mde}")

    # ---- derive treatment rate ----------------------------------------------
    if relative:
        treatment_rate = baseline_rate * (1.0 + mde)
    else:
        treatment_rate = baseline_rate + mde

    if not (0.0 < treatment_rate < 1.0):
        raise ValueError(
            f"Computed treatment rate ({treatment_rate:.4f}) falls outside "
            f"(0, 1).  Check your baseline_rate and mde combination."
        )

    # ---- effect size & solve ------------------------------------------------
    effect_size = _cohens_h(baseline_rate, treatment_rate)
    solver = NormalIndPower()
    n = solver.solve_power(
        effect_size=effect_size,
        alpha=alpha,
        power=power,
        ratio=1.0,
        alternative="two-sided",
    )

    return {
        "required_n_per_group": math.ceil(n),
        "baseline_rate": baseline_rate,
        "mde": mde,
        "alpha": alpha,
        "power": power,
    }


def sensitivity_table(
    baseline_rate: float,
    mde_list: List[float],
    alpha: float = 0.05,
    power: float = 0.80,
    relative: bool = True,
) -> pd.DataFrame:
    """Build a sensitivity table of required sample sizes across MDE values.

    Calls :func:`required_sample_size` for each MDE in *mde_list* and
    collects the results into a tidy ``pd.DataFrame``.

    Parameters
    ----------
    baseline_rate : float
        The expected conversion rate of the control group.
    mde_list : list of float
        A sequence of MDE values to evaluate.
    alpha : float, default 0.05
        Significance level.
    power : float, default 0.80
        Desired statistical power.
    relative : bool, default True
        Whether each MDE value is a relative lift (``True``) or an absolute
        difference (``False``).

    Returns
    -------
    pd.DataFrame
        A DataFrame with one row per MDE value and columns:

        - ``mde`` — the MDE value.
        - ``required_n_per_group`` — required sample size per variant.
        - ``baseline_rate``, ``alpha``, ``power`` — echoed parameters.

    Examples
    --------
    >>> df = sensitivity_table(0.10, [0.01, 0.02, 0.05, 0.10])
    >>> list(df.columns)  # doctest: +SKIP
    ['mde', 'required_n_per_group', 'baseline_rate', 'alpha', 'power']
    """
    rows = []
    for mde_val in mde_list:
        result = required_sample_size(
            baseline_rate=baseline_rate,
            mde=mde_val,
            alpha=alpha,
            power=power,
            relative=relative,
        )
        rows.append(result)

    df = pd.DataFrame(rows)
    # Reorder columns so mde comes first for readability
    column_order = ["mde", "required_n_per_group", "baseline_rate", "alpha", "power"]
    return df[column_order]


def calculate_sample_size(
    metric_type: str,
    baseline_value: float,
    mde: float,
    alpha: float = 0.05,
    beta: float = 0.2,
    std_dev: Optional[float] = None,
) -> int:
    """Calculate the required sample size per variant for a given statistical power.

    This is a convenience wrapper that dispatches to the appropriate method
    based on ``metric_type``.

    Parameters
    ----------
    metric_type : str
        The type of the metric: ``'binary'`` (proportion) or ``'continuous'``.
    baseline_value : float
        The baseline mean or conversion rate of the control group.
    mde : float
        The Minimum Detectable Effect (absolute difference to detect).
    alpha : float, default 0.05
        The significance level (Type I error rate).
    beta : float, default 0.2
        The Type II error rate (power = 1 − beta).
    std_dev : float, optional
        The standard deviation of the continuous metric.  Required when
        ``metric_type='continuous'``; ignored for ``'binary'``.

    Returns
    -------
    int
        The required sample size per variant (rounded up).

    Raises
    ------
    ValueError
        If ``metric_type`` is not ``'binary'`` or ``'continuous'``, or if
        ``std_dev`` is missing for a continuous metric.
    """
    power = 1.0 - beta

    if metric_type == "binary":
        result = required_sample_size(
            baseline_rate=baseline_value,
            mde=mde,
            alpha=alpha,
            power=power,
            relative=False,
        )
        return result["required_n_per_group"]

    if metric_type == "continuous":
        if std_dev is None or std_dev <= 0:
            raise ValueError(
                "std_dev must be a positive number for continuous metrics."
            )
        # Cohen's d = absolute MDE / pooled std dev
        effect_size = abs(mde) / std_dev
        solver = NormalIndPower()
        n = solver.solve_power(
            effect_size=effect_size,
            alpha=alpha,
            power=power,
            ratio=1.0,
            alternative="two-sided",
        )
        return math.ceil(n)

    raise ValueError(
        f"metric_type must be 'binary' or 'continuous', got '{metric_type}'"
    )
