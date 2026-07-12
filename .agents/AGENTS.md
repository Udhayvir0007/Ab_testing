# Project Rules

## Update: This project is now a general-purpose tool, not a single analysis.

- NEVER hardcode column names (e.g. "converted", "group") in the core 
  statistics engine. All functions must accept column names as parameters, 
  set via the Streamlit UI's column-mapping step.
- The statistics engine (ab_engine/) must be UI-agnostic — it should work 
  identically if called from Streamlit, a notebook, or a test script. 
  Never put st.* Streamlit calls inside ab_engine/.
- Auto-detect metric type (binary vs continuous) from the data itself, 
  don't assume — a binary column has exactly 2 unique values; report which 
  test was auto-selected and why, don't silently pick one.
- The demo notebook (demo.ipynb) is a thin example that imports and calls 
  ab_engine — it must NOT reimplement any statistics logic itself.
