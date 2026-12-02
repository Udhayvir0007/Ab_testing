# A/B Testing Analysis Suite

An interactive Streamlit application and modular Python statistical package (`ab_engine`) for validating, analyzing, visualizing, and reporting A/B experiment results from CSV datasets.

---

## 1. Overview

The project separates the Streamlit user interface and report generator (`app.py`) from the core statistical and plotting routines (`ab_engine`), keeping experiment analysis dynamic rather than tied to hardcoded column names[cite: 2, 8].

It supports:
- Uploading experiment CSVs, previewing data, and mapping group and numeric metric columns[cite: 2].
- Cleaning mismatched `landing_page` assignments when present and running Sample Ratio Mismatch (SRM) checks before inference[cite: 2, 8].
- Auto-detecting binary versus continuous metrics and running hypothesis tests with p-values, effect sizes, and confidence intervals[cite: 2, 3, 8].
- Estimating annualized revenue impact ranges from confidence intervals and generating a **Ship**, **Ship with Monitoring**, or **Do Not Ship** recommendation[cite: 2].
- Viewing a print-friendly layout or exporting a PDF report (`ab_report.pdf`)[cite: 2, 9].

---

## 2. Project Structure

```text
ab-testing-suite/
├── ab_engine/
│   ├── __init__.py           # Package exports
│   ├── sample_size.py        # Power analysis & sample size calculation
│   ├── srm.py                # Sample ratio mismatch (SRM) checks
│   ├── inference.py          # Metric detection & statistical tests
│   └── viz.py                # Distribution & comparison plots
├── app.py                    # Streamlit UI, revenue calculator, verdict logic, & PDF export
├── demo.ipynb                # Walkthrough notebook on sample experiment data
├── sample_data/
│   └── example_ab_test.csv   # Sample experiment CSV
└── requirements.txt          # Python dependencies
