# Checkout A/B Testing Tool

A robust, modular, and UI-agnostic statistical testing package designed to evaluate A/B test data.

## Project Structure

```text
checkout-ab-test/
├── ab_engine/
│   ├── __init__.py           # package exports
│   ├── sample_size.py        # power analysis & sample size calculator
│   ├── srm.py                # sample ratio mismatch (SRM) checks
│   ├── inference.py          # statistical testing (Z-test, T-test, etc.)
│   └── viz.py                # visualization figure builders
├── app.py                    # Streamlit UI (imports ab_engine only, no logic)
├── demo.ipynb                # Demo notebook showing usage of ab_engine
├── sample_data/
│   └── example_ab_test.csv   # Kaggle sample dataset
└── requirements.txt          # Python dependencies
```

## Architectural Guidelines

1. **No Hardcoded Column Names**: All engine functions in `ab_engine/` accept column mappings dynamically (no hardcoded `"converted"`, `"group"`, etc.).
2. **UI-Agnostic Engine**: The package `ab_engine/` contains pure python statistical and plotting routines. No Streamlit (`st.*`) functions may reside within `ab_engine/`.
3. **Auto-Detection of Metrics**: The engine automatically detects the metric type (binary vs continuous) and selects the appropriate test, reporting the selection rationale to the caller.
4. **Notebooks & UI as Wrappers**: Both `app.py` and `demo.ipynb` import `ab_engine` and do not duplicate statistical formulas.
