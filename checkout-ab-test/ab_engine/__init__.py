"""AB Engine: A UI-agnostic library for statistical power analysis, Sample Ratio Mismatch (SRM) checks,
hypothesis testing, and experiment visualizations.
"""

from .sample_size import calculate_sample_size, required_sample_size, sensitivity_table
from .srm import check_srm
from .inference import detect_metric_type, run_inference
from .viz import plot_distributions, plot_sample_size_sensitivity

__all__ = [
    "calculate_sample_size",
    "required_sample_size",
    "sensitivity_table",
    "check_srm",
    "detect_metric_type",
    "run_inference",
    "plot_distributions",
    "plot_sample_size_sensitivity",
]
