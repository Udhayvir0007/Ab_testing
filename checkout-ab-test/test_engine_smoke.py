"""Smoke-test script for ab_engine — manual verification, not a pytest suite.

Generates a small synthetic dataset and exercises the three core modules:
  1. sample_size.required_sample_size()
  2. srm.check_srm()
  3. inference.run_inference()

Run:  python3 test_engine_smoke.py
"""

import numpy as np
import pandas as pd

from ab_engine.sample_size import required_sample_size
from ab_engine.srm import check_srm
from ab_engine.inference import detect_metric_type, run_inference

# ── Reproducible synthetic data ──────────────────────────────────────────
SEED = 42
N_PER_GROUP = 100
CONTROL_RATE = 0.10
TREATMENT_RATE = 0.15

rng = np.random.default_rng(SEED)

control_conv = rng.binomial(1, CONTROL_RATE, N_PER_GROUP)
treatment_conv = rng.binomial(1, TREATMENT_RATE, N_PER_GROUP)

data = pd.DataFrame({
    "group": ["control"] * N_PER_GROUP + ["treatment"] * N_PER_GROUP,
    "converted": list(control_conv) + list(treatment_conv),
})

print("=" * 60)
print("SYNTHETIC DATA SUMMARY")
print("=" * 60)
print(f"  Rows:              {len(data)}")
print(f"  Control  n={N_PER_GROUP}, observed rate = {control_conv.mean():.2%}")
print(f"  Treatment n={N_PER_GROUP}, observed rate = {treatment_conv.mean():.2%}")
print()

# ── 1. Sample-size calculation ───────────────────────────────────────────
print("=" * 60)
print("1. SAMPLE SIZE  (required_sample_size)")
print("=" * 60)
ss = required_sample_size(
    baseline_rate=CONTROL_RATE,
    mde=0.05,          # 5 % relative lift
    alpha=0.05,
    power=0.80,
    relative=True,
)
for k, v in ss.items():
    print(f"  {k:25s} = {v}")
print()

# ── 2. SRM check ────────────────────────────────────────────────────────
print("=" * 60)
print("2. SRM CHECK  (check_srm)")
print("=" * 60)
group_counts = data["group"].value_counts().to_dict()
expected_ratio = {"control": 0.5, "treatment": 0.5}
srm = check_srm(group_counts, expected_ratio, threshold=0.01)
for k, v in srm.items():
    print(f"  {k:25s} = {v}")
print()

# ── 3. Inference ─────────────────────────────────────────────────────────
print("=" * 60)
print("3. INFERENCE  (run_inference)")
print("=" * 60)
control_series = data.loc[data["group"] == "control", "converted"]
variant_series = data.loc[data["group"] == "treatment", "converted"]

# Show auto-detected metric type
mt = detect_metric_type(pd.concat([control_series, variant_series]))
print(f"  {'auto-detected metric_type':25s} = {mt}")
print()

result = run_inference(control_series, variant_series, metric_type=mt, alpha=0.05)
for k, v in result.items():
    if isinstance(v, float):
        print(f"  {k:25s} = {v:.6g}")
    else:
        print(f"  {k:25s} = {v}")
print()

print("=" * 60)
print("✅  Smoke test complete — all modules returned successfully.")
print("=" * 60)
