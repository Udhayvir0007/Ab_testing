import pandas as pd
from ab_engine.viz import plot_distributions
from ab_engine.inference import run_inference
import matplotlib.pyplot as plt
from ab_engine.srm import check_srm
from ab_engine import detect_metric_type

# Load data
df = pd.read_csv("sample_data/example_ab_test.csv")
control = df[df["group"] == "control"]["converted"]
variant = df[df["group"] == "treatment"]["converted"]
fig = plot_distributions(control, variant, "converted")
inf = run_inference(control, variant, metric_type="binary", alpha=0.05)
srm = check_srm({"control": len(control), "treatment": len(variant)}, expected_ratio={"control": 0.5, "treatment": 0.5})

session_state = {
    "fig": fig, "inference_result": inf, "srm_result": srm,
    "verdict": {"verdict": "Monitoring", "rationale": "Test.", "stat_sig": False, "practical_sig": False},
    "metric_col": "converted", "metric_type": "binary", "alpha_used": 0.05, "power": 0.80,
    "control_n": len(control), "variant_n": len(variant), "num_removed": 0, "explanation": "Exp",
    "annual_lo": -100, "annual_hi": 100, "metric_annotation": "Metric", "srm_annotation": "SRM"
}

import app
html = app.generate_report_html(session_state)

import re
# Carefully strip out the @page blocks because xhtml2pdf doesn't support nested @bottom-right
# We replace the entire @page {...} and @page:first {...} with a simple @page { size: letter; margin: 1in; }
html_clean = re.sub(r'@page\s*\{.*?\}\s*\}\s*@page:first\s*\{.*?\}', '@page { size: letter; margin: 1in; }', html, flags=re.DOTALL)

from xhtml2pdf import pisa
from io import BytesIO
buf = BytesIO()
pisa.CreatePDF(html_clean, dest=buf)
print("PDF generated successfully! Length:", len(buf.getvalue()))
