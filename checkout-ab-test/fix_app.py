import re

with open("app.py", "r") as f:
    content = f.read()

import update_app

# 1. Add CSS annotation to inject_custom_css
content = content.replace(
    ".stButton>button:hover { border-color: #1A1A1A !important; color: #1A1A1A !important; }",
    ".stButton>button:hover { border-color: #1A1A1A !important; color: #1A1A1A !important; }\n    \n    /* Typography Utilities */\n    .annotation { font-size: 13px; color: #888888; font-style: italic; margin-top: 4px; margin-bottom: 8px; font-weight: normal; }"
)

# 2. Add Sidebar Annotations
content = content.replace(
    '''        st.markdown("### Significance Parameters")
        alpha = st.slider(
            "Significance level (α)",
            min_value=0.01,
            max_value=0.20,
            value=0.05,
            step=0.01,
        )''',
    '''        st.markdown("### Significance Parameters")
        alpha = st.slider(
            "Significance level (α)",
            min_value=0.01,
            max_value=0.20,
            value=0.05,
            step=0.01,
        )
        st.markdown(f'<div class="annotation" style="margin-top:-12px; margin-bottom:12px">We accept a {int(alpha * 100)}% chance of wrongly declaring a winner when there isn\\'t really one — the industry-standard risk tolerance.</div>', unsafe_allow_html=True)'''
)

content = content.replace(
    '''        power = st.slider(
            "Statistical power (1 − β)",
            min_value=0.50,
            max_value=0.99,
            value=0.80,
            step=0.01,
        )''',
    '''        power = st.slider(
            "Statistical power (1 − β)",
            min_value=0.50,
            max_value=0.99,
            value=0.80,
            step=0.01,
        )
        st.markdown(f'<div class="annotation" style="margin-top:-12px; margin-bottom:12px">We designed this test to have an {int(power * 100)}% chance of catching a real effect if one truly exists — a {int((1 - power) * 100)}% risk of missing a real win.</div>', unsafe_allow_html=True)'''
)

content = content.replace(
    '''        metric_col = st.selectbox(
            "Metric column",
            metric_options,
            help="The numeric metric you want to compare across groups.",
        )''',
    '''        metric_col = st.selectbox(
            "Metric column",
            metric_options,
            help="The numeric metric you want to compare across groups.",
        )
        # Note: at this point we don't know if metric is binary or continuous, so we'll wait to add the annotation until results.'''
)

# Insert generate_report_html and generate_pdf_report BEFORE def main():
content = content.replace("def main():", update_app.pdf_new + "\n\ndef main():")

content = content.replace(
    '''            # ---- Auto-detect metric type ------------------------------
            combined = pd.concat([control_series, variant_series])
            metric_type = detect_metric_type(combined)''',
    update_app.annotation_state
)

content = content.replace(update_app.srm_html_old, update_app.srm_html_new)
content = content.replace(update_app.results_html_old, update_app.results_html_new)
content = content.replace(update_app.impact_html_old, update_app.impact_html_new)
content = content.replace(update_app.verdict_html_old, update_app.verdict_html_new)

# Insert the download section at the end of main
download_section = update_app.download_new.replace("    # =", "    # =")
sig_c2_block = '''    sig_c2.metric(
        "Practical Significance",
        "Yes ✅" if verdict["practical_sig"] else "No ❌",
    )'''

content = content.replace(sig_c2_block, sig_c2_block + "\n\n" + download_section)

# Insert fallback dataset at the top of main() file loading
content = content.replace('''    if uploaded_file is not None:
        try:
            df = pd.read_csv(uploaded_file)
            st.session_state["data"] = df
        except Exception as e:
            st.error(f"Error loading file: {e}")
            return''', '''    if uploaded_file is not None:
        try:
            df = pd.read_csv(uploaded_file)
            st.session_state["data"] = df
        except Exception as e:
            st.error(f"Error loading file: {e}")
            return
    else:
        # Fallback for testing
        try:
            df = pd.read_csv("sample_data/example_ab_test.csv")
            st.session_state["data"] = df
            st.info("Using default `example_ab_test.csv` dataset. Upload a file above to replace it.")
        except Exception:
            pass''')

with open("app.py", "w") as f:
    f.write(content)
