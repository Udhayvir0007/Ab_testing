"""Module for A/B test inference: automated test selection and execution."""

import numpy as np
import pandas as pd
# pyrefly: ignore [missing-import]
import scipy.stats as stats
# pyrefly: ignore [missing-import]
import statsmodels.stats.proportion as proportion
# pyrefly: ignore [missing-import]
from statsmodels.stats.multitest import multipletests
# pyrefly: ignore [missing-import]
from statsmodels.stats.proportion import confint_proportions_2indep

def detect_metric_type(series: pd.Series) -> str:
    """Auto-detect if a metric is binary or continuous.
    
    Returns "binary" if the series has exactly 2 unique values, 
    else "continuous".
    """
    unique_vals = series.dropna().unique()
    if len(unique_vals) == 2:
        return "binary"
    return "continuous"

def run_inference(
    control_data: pd.Series,
    variant_data: pd.Series,
    metric_type: str = None,
    alpha: float = 0.05,
) -> dict:
    """Select the appropriate statistical test, perform inference, and return detailed results.

    Parameters
    ----------
    control_data : pd.Series
        The control group data.
    variant_data : pd.Series
        The variant group data.
    metric_type : str, optional
        'binary' or 'continuous'. If None, it will be auto-detected.
    alpha : float, default 0.05
        Significance level used for confidence intervals and for comparing
        parametric vs non-parametric test agreement.

    Returns
    -------
    dict
        A dictionary containing p_value, effect_size, ci_low, ci_high,
        test_used, reasoning, and potentially tests_disagree flag.
    """
    control_data = control_data.dropna()
    variant_data = variant_data.dropna()
    
    if metric_type is None:
        combined = pd.concat([control_data, variant_data])
        metric_type = detect_metric_type(combined)
        
    result = {
        "p_value": None,
        "effect_size": None,
        "ci_low": None,
        "ci_high": None,
        "test_used": None,
        "reasoning": None
    }
    
    if metric_type == "binary":
        count = np.array([variant_data.sum(), control_data.sum()])
        nobs = np.array([len(variant_data), len(control_data)])
        
        stat, pval = proportion.proportions_ztest(count, nobs)
        
        # CI on the difference (width driven by caller-supplied alpha)
        ci_low, ci_high = confint_proportions_2indep(
            count[0], nobs[0], count[1], nobs[1], compare='diff', alpha=alpha
        )
        
        diff = variant_data.mean() - control_data.mean()
        
        result["p_value"] = pval
        result["effect_size"] = diff
        result["ci_low"] = ci_low
        result["ci_high"] = ci_high
        result["test_used"] = "proportions_ztest"
        result["reasoning"] = "Metric was detected as binary (exactly 2 unique values). Used Proportions Z-Test to compare conversion rates."
        
    else:
        # Welch's t-test
        t_stat, t_pval = stats.ttest_ind(variant_data, control_data, equal_var=False)
        
        # Mann-Whitney U
        u_stat, u_pval = stats.mannwhitneyu(variant_data, control_data, alternative='two-sided')
        
        # Skewness
        combined = pd.concat([control_data, variant_data])
        skewness = stats.skew(combined)
        
        # Compare significance at the caller-supplied alpha
        t_sig = t_pval < alpha
        u_sig = u_pval < alpha
        tests_disagree = (t_sig != u_sig)
        
        # Calculate Effect size and CI for Welch's t-test
        diff = variant_data.mean() - control_data.mean()
        
        se_c = control_data.var(ddof=1) / len(control_data)
        se_v = variant_data.var(ddof=1) / len(variant_data)
        se_diff = np.sqrt(se_c + se_v)
        
        df = (se_c + se_v)**2 / ((se_c**2 / (len(control_data)-1)) + (se_v**2 / (len(variant_data)-1)))
        t_crit = stats.t.ppf(1.0 - alpha / 2.0, df)
        
        ci_low = diff - t_crit * se_diff
        ci_high = diff + t_crit * se_diff
        
        result["p_value"] = t_pval
        result["effect_size"] = diff
        result["ci_low"] = ci_low
        result["ci_high"] = ci_high
        result["test_used"] = "Welch's t-test"
        result["tests_disagree"] = tests_disagree
        
        reasoning = "Metric was detected as continuous. Used Welch's t-test (equal_var=False) to compare means robustly."
        if tests_disagree:
            reasoning += f" Warning: Welch's t-test and Mann-Whitney U disagreed on significance (alpha={alpha}). Data skewness is {skewness:.2f}."
            
        result["reasoning"] = reasoning
        
    return result

def apply_multiple_testing_correction(p_values: list, method: str = "fdr_bh") -> list:
    """Apply multiple testing correction to a list of p-values."""
    reject, pvals_corrected, _, _ = multipletests(p_values, method=method)
    return pvals_corrected.tolist()
