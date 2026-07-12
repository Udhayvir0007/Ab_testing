"""Module for performing Sample Ratio Mismatch (SRM) checks."""

# pyrefly: ignore [missing-import]
import scipy.stats


def check_srm(group_counts: dict, expected_ratio: dict, threshold: float = 0.01) -> dict:
    """
    Perform a Chi-Square Goodness-of-Fit test to detect Sample Ratio Mismatch (SRM).

    Parameters
    ----------
    group_counts : dict
        A dictionary mapping group names to their observed sample sizes.
    expected_ratio : dict
        A dictionary mapping group names to their expected allocation ratios or proportions.
    threshold : float, default 0.01
        Significance level for the SRM test.

    Returns
    -------
    dict
        A dictionary containing:
        - 'passed': bool, True if NO SRM is detected (p-value >= threshold).
        - 'p_value': float, the computed p-value from the chi-square test.
        - 'chi2_stat': float, the computed chi-square statistic.
        - 'message': str, a human-readable explanation of the result.
    """
    keys = list(group_counts.keys())
    for k in keys:
        if k not in expected_ratio:
            raise ValueError(f"Group '{k}' found in group_counts but missing in expected_ratio.")

    total_count = sum(group_counts.values())
    total_ratio = sum(expected_ratio[k] for k in keys)

    if total_count == 0:
        return {
            "passed": True,
            "p_value": 1.0,
            "chi2_stat": 0.0,
            "message": "No data to check for SRM."
        }

    observed = [group_counts[k] for k in keys]
    expected = [total_count * (expected_ratio[k] / total_ratio) for k in keys]

    chi2_stat, p_value = scipy.stats.chisquare(f_obs=observed, f_exp=expected)

    passed = bool(p_value >= threshold)
    if passed:
        message = f"No SRM detected (p-value={p_value:.4g} >= {threshold}). The observed counts match expected ratios."
    else:
        message = f"SRM detected (p-value={p_value:.4g} < {threshold}). The observed counts deviate significantly from expected ratios."

    return {
        "passed": passed,
        "p_value": float(p_value),
        "chi2_stat": float(chi2_stat),
        "message": message
    }
