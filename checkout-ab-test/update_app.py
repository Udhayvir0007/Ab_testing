import re

with open("app.py", "r") as f:
    content = f.read()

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

# 3. Add column mapping annotation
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


# 4. Replace generate_pdf_report with generate_report_html and generate_pdf_report
pdf_old = """def generate_pdf_report(session_state) -> bytes:
    import base64
    from io import BytesIO
    from weasyprint import HTML
    
    fig = session_state["fig"]
    inference = session_state["inference_result"]
    srm = session_state["srm_result"]
    verdict = session_state["verdict"]

    # Save figure to base64
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
    buf.seek(0)
    img_b64 = base64.b64encode(buf.read()).decode("utf-8")
    
    html_template = f\"\"\"
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=Inter:wght@400;600&family=Source+Serif+4:opsz,wght@8..60,400;600&display=swap');
            body {{ font-family: 'Inter', sans-serif; font-size: 11pt; color: #1A1A1A; background-color: white; }}
            h1, h2, h3 {{ font-family: 'Source Serif 4', serif; margin-top: 24px; font-weight: 600; color: #1A1A1A; }}
            .mono {{ font-family: 'IBM Plex Mono', monospace; text-align: right; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 16px; margin-bottom: 24px; page-break-inside: avoid; }}
            th, td {{ border: 1px solid #E0DED8; padding: 8px 12px; }}
            th {{ text-align: left; color: #6B6B6B; font-weight: 600; font-size: 10pt; }}
            hr {{ border: 0; border-top: 1px solid #E0DED8; margin: 40px 0; }}
            figure {{ text-align: center; margin-top: 24px; page-break-inside: avoid; }}
            figcaption {{ margin-top: 8px; font-size: 10pt; color: #6B6B6B; }}
            .page-break {{ page-break-before: always; }}
            @page {{
                size: letter; margin: 1in;
                @bottom-right {{ content: "Page " counter(page) " of " counter(pages); font-family: 'Inter', sans-serif; font-size: 9pt; color: #6B6B6B; }}
                @top-left {{ content: "A/B Test Analysis Report"; font-family: 'Inter', sans-serif; font-size: 9pt; color: #6B6B6B; }}
            }}
            @page:first {{ @bottom-right {{ content: normal; }} @top-left {{ content: normal; }} }}
        </style>
    </head>
    <body>
        <h1 style="font-size: 24pt; margin-bottom: 8px;">A/B Test Analysis Report</h1>
        <p style="color: #6B6B6B; margin-top: 0;">Date: {datetime.date.today().strftime('%Y-%m-%d')}</p>
        <hr>
        <div class="page-break"></div>
        
        <h2>1. Experiment Design</h2>
        <p><strong>Primary Metric:</strong> {session_state['metric_col']} ({session_state['metric_type']})</p>
        <p><strong>Significance Level (&alpha;):</strong> <span class="mono">{session_state['alpha_used']}</span></p>
        <p><strong>Statistical Power:</strong> <span class="mono">{session_state['power']}</span></p>
        
        <h2>2. Data Quality</h2>
        <p>Before analysis, data was validated for tracking integrity and sample ratio mismatches.</p>
        <table>
            <tr><th>Metric</th><th style="text-align: right;">Value</th></tr>
            <tr><td>Total N</td><td class="mono">{(session_state['control_n'] + session_state['variant_n']):,}</td></tr>
            <tr><td>Rows removed (Mismatched assignment)</td><td class="mono">{session_state['num_removed']:,}</td></tr>
            <tr><td>SRM Check Passed</td><td class="mono">{"Yes" if srm['passed'] else "No"}</td></tr>
            <tr><td>SRM p-value</td><td class="mono">{srm['p_value']:.4f}</td></tr>
        </table>
        
        <h2>3. Statistical Results</h2>
        <table>
            <tr><th>Metric</th><th style="text-align: right;">Value</th></tr>
            <tr><td>p-value</td><td class="mono">{inference['p_value']:.4f}</td></tr>
            <tr><td>Effect Size (Lift)</td><td class="mono">{inference['effect_size']:.4g}</td></tr>
            <tr><td>95% CI Lower Bound</td><td class="mono">{inference['ci_low']:.4g}</td></tr>
            <tr><td>95% CI Upper Bound</td><td class="mono">{inference['ci_high']:.4g}</td></tr>
        </table>
        <p><strong>Test Used:</strong> {inference['test_used']}. {inference['reasoning']}</p>
        
        <h2>4. Visualization</h2>
        <figure>
            <img src="data:image/png;base64,{img_b64}" style="max-width: 100%; height: auto;">
            <figcaption>Figure 1. Conversion rate comparison, control vs variant.</figcaption>
        </figure>
        
        <h2>5. Business Impact</h2>
        <p>{session_state['explanation']}</p>
        <ul>
            <li>Estimated Annual Impact (Low): <span class="mono">${session_state['annual_lo']:,.0f}</span></li>
            <li>Estimated Annual Impact (High): <span class="mono">${session_state['annual_hi']:,.0f}</span></li>
        </ul>
        
        <h2>6. Recommendation</h2>
        <h3 style="font-size: 18pt;">{verdict['verdict']}</h3>
        <p>{verdict['rationale']}</p>
    </body>
    </html>
    \"\"\"
    
    return HTML(string=html_template).write_pdf()"""

pdf_new = """def generate_report_html(session_state) -> str:
    import base64
    from io import BytesIO
    
    fig = session_state["fig"]
    inference = session_state["inference_result"]
    srm = session_state["srm_result"]
    verdict = session_state["verdict"]

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
    buf.seek(0)
    img_b64 = base64.b64encode(buf.read()).decode("utf-8")
    
    html_template = f\"\"\"
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=Inter:wght@400;600&family=Source+Serif+4:opsz,wght@8..60,400;600&display=swap');
            body {{ font-family: 'Inter', sans-serif; font-size: 11pt; color: #1A1A1A; background-color: white; }}
            h1, h2, h3 {{ font-family: 'Source Serif 4', serif; margin-top: 24px; font-weight: 600; color: #1A1A1A; }}
            .mono {{ font-family: 'IBM Plex Mono', monospace; text-align: right; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 16px; margin-bottom: 24px; page-break-inside: avoid; }}
            th, td {{ border: 1px solid #E0DED8; padding: 8px 12px; }}
            th {{ text-align: left; color: #6B6B6B; font-weight: 600; font-size: 10pt; }}
            hr {{ border: 0; border-top: 1px solid #E0DED8; margin: 40px 0; }}
            figure {{ text-align: center; margin-top: 24px; page-break-inside: avoid; }}
            figcaption {{ margin-top: 8px; font-size: 10pt; color: #6B6B6B; }}
            .page-break {{ page-break-before: always; }}
            .annotation {{ font-size: 9pt; color: #888888; font-style: italic; margin-top: 4px; margin-bottom: 8px; line-height: 1.2; font-weight: normal; }}
            @page {{
                size: letter; margin: 1in;
                @bottom-right {{ content: "Page " counter(page) " of " counter(pages); font-family: 'Inter', sans-serif; font-size: 9pt; color: #6B6B6B; }}
                @top-left {{ content: "A/B Test Analysis Report"; font-family: 'Inter', sans-serif; font-size: 9pt; color: #6B6B6B; }}
            }}
            @page:first {{ @bottom-right {{ content: normal; }} @top-left {{ content: normal; }} }}
        </style>
    </head>
    <body>
        <h1 style="font-size: 24pt; margin-bottom: 8px;">A/B Test Analysis Report</h1>
        <p style="color: #6B6B6B; margin-top: 0;">Date: {datetime.date.today().strftime('%Y-%m-%d')}</p>
        <hr>
        <div class="page-break"></div>
        
        <h2>1. Experiment Design</h2>
        <p style="margin-bottom: 4px;"><strong>Primary Metric:</strong> {session_state['metric_col']} ({session_state['metric_type']})</p>
        <div class="annotation">{session_state['metric_annotation']}</div>
        <p style="margin-bottom: 4px;"><strong>Significance Level (&alpha;):</strong> <span class="mono">{session_state['alpha_used']}</span></p>
        <div class="annotation">We accept a {int(session_state['alpha_used'] * 100)}% chance of wrongly declaring a winner when there isn't really one — the industry-standard risk tolerance.</div>
        <p style="margin-bottom: 4px;"><strong>Statistical Power:</strong> <span class="mono">{session_state['power']}</span></p>
        <div class="annotation">We designed this test to have an {int(session_state['power'] * 100)}% chance of catching a real effect if one truly exists — a {int((1 - session_state['power']) * 100)}% risk of missing a real win.</div>
        
        <h2>2. Data Quality</h2>
        <p>Before analysis, data was validated for tracking integrity and sample ratio mismatches.</p>
        <table>
            <tr><th>Metric</th><th style="text-align: right;">Value</th></tr>
            <tr>
                <td>Total N<div class="annotation">The number of users whose data we could actually use after cleaning.</div></td>
                <td class="mono">{(session_state['control_n'] + session_state['variant_n']):,}</td>
            </tr>
            <tr>
                <td>Rows removed (Mismatched assignment)<div class="annotation">These users had a tracking glitch — assigned to one group but shown the other page — so we excluded them to keep results trustworthy.</div></td>
                <td class="mono">{session_state['num_removed']:,}</td>
            </tr>
            <tr>
                <td>SRM Check Passed<div class="annotation">{session_state['srm_annotation']}</div></td>
                <td class="mono">{"Yes" if srm['passed'] else "No"}</td>
            </tr>
            <tr><td>SRM p-value</td><td class="mono">{srm['p_value']:.4f}</td></tr>
        </table>
        
        <h2>3. Statistical Results</h2>
        <table>
            <tr><th>Metric</th><th style="text-align: right;">Value</th></tr>
            <tr>
                <td>p-value<div class="annotation">The probability this result could happen by pure chance if the new change actually made no difference. Below {session_state['alpha_used']} means we're confident it's a real effect, not luck.</div></td>
                <td class="mono">{inference['p_value']:.4f}</td>
            </tr>
            <tr>
                <td>Effect Size (Lift)<div class="annotation">The actual difference in conversion rate between the two groups — the practical size of the change, positive or negative.</div></td>
                <td class="mono">{inference['effect_size']:.4g}</td>
            </tr>
            <tr>
                <td>95% CI (Lower, Upper)<div class="annotation">We're 95% confident the true effect falls somewhere in this range. If this range includes zero, we can't be sure the effect is real at all.</div></td>
                <td class="mono">[{inference['ci_low']:.4g}, {inference['ci_high']:.4g}]</td>
            </tr>
        </table>
        <p><strong>Test Used:</strong> {inference['test_used']}. {inference['reasoning']}</p>
        
        <h2>4. Visualization</h2>
        <figure>
            <img src="data:image/png;base64,{img_b64}" style="max-width: 100%; height: auto;">
            <figcaption>Figure 1. Conversion rate comparison, control vs variant.</figcaption>
        </figure>
        
        <h2>5. Business Impact</h2>
        <p>{session_state['explanation']}</p>
        <ul>
            <li>Estimated Annual Impact (Low): <span class="mono">${session_state['annual_lo']:,.0f}</span></li>
            <li>Estimated Annual Impact (High): <span class="mono">${session_state['annual_hi']:,.0f}</span></li>
        </ul>
        <div class="annotation">The realistic best-case and worst-case revenue outcome if this change were rolled out to all users, based on the range of uncertainty above — not a single guaranteed number.</div>
        
        <h2>6. Recommendation</h2>
        <h3 style="font-size: 18pt; margin-bottom: 4px;">{verdict['verdict']}</h3>
        <div class="annotation" style="margin-bottom: 12px;">This recommendation is based on statistical confidence, not just the size of the difference — a small, uncertain result is treated differently from a large, confirmed one.</div>
        <p>{verdict['rationale']}</p>
    </body>
    </html>
    \"\"\"
    return html_template

def generate_pdf_report(session_state) -> bytes:
    from xhtml2pdf import pisa
    from io import BytesIO
    html_str = generate_report_html(session_state)
    buf = BytesIO()
    pisa.CreatePDF(html_str, dest=buf)
    return buf.getvalue()"""

content = content.replace(pdf_old, pdf_new)


# 5. Populate annotations into session state
annotation_state = '''            # ---- Auto-detect metric type ------------------------------
            combined = pd.concat([control_series, variant_series])
            metric_type = detect_metric_type(combined)
            
            st.session_state["metric_annotation"] = (
                "This is the single outcome we're judging success by — whether a user completed a purchase or not."
                if metric_type == "binary"
                else "This is the single outcome we're judging success by — measuring the continuous value generated by each user."
            )
            st.session_state["srm_annotation"] = (
                "Confirms users were split fairly evenly between groups, as intended — if this had failed, the whole test would be untrustworthy regardless of the results below."
                if srm_result["passed"]
                else "Users were NOT split evenly between groups — this tracking failure means the whole test is untrustworthy regardless of the results below."
            )'''

content = content.replace(
    '''            # ---- Auto-detect metric type ------------------------------
            combined = pd.concat([control_series, variant_series])
            metric_type = detect_metric_type(combined)''',
    annotation_state
)

# 6. SRM HTML Table in Live UI
srm_html_old = '''    srm_html = f"""
    <table class="results-table">
        <tr><th>Metric</th><th style="text-align: right;">Value</th></tr>
        <tr><td>SRM p-value</td><td class="numeric">{srm_result['p_value']:.4f}</td></tr>
        <tr><td>χ² statistic</td><td class="numeric">{srm_result['chi2_stat']:.4f}</td></tr>
    </table>
    """'''
srm_html_new = '''    srm_html = f"""
    <table class="results-table">
        <tr><th>Metric</th><th style="text-align: right;">Value</th></tr>
        <tr>
            <td>Total N<div class="annotation">The number of users whose data we could actually use after cleaning.</div></td>
            <td class="numeric">{(st.session_state.get('control_n', 0) + st.session_state.get('variant_n', 0)):,}</td>
        </tr>
        <tr>
            <td>Rows removed (Mismatched assignment)<div class="annotation">These users had a tracking glitch — assigned to one group but shown the other page — so we excluded them to keep results trustworthy.</div></td>
            <td class="numeric">{st.session_state.get('num_removed', 0):,}</td>
        </tr>
        <tr>
            <td>SRM Check Passed<div class="annotation">{st.session_state.get('srm_annotation', '')}</div></td>
            <td class="numeric">{"Yes" if srm_result['passed'] else "No"}</td>
        </tr>
        <tr><td>SRM p-value</td><td class="numeric">{srm_result['p_value']:.4f}</td></tr>
    </table>
    """'''
content = content.replace(srm_html_old, srm_html_new)


# 7. Results HTML Table in Live UI
results_html_old = '''    results_html = f"""
    <table class="results-table">
        <tr><th>Metric</th><th style="text-align: right;">Value</th></tr>
        <tr><td>Test Used</td><td class="numeric">{inference_result['test_used']}</td></tr>
        <tr><td>Control N</td><td class="numeric">{st.session_state['control_n']:,}</td></tr>
        <tr><td>Variant N</td><td class="numeric">{st.session_state['variant_n']:,}</td></tr>
        <tr><td>p-value</td><td class="numeric">{inference_result['p_value']:.4f}</td></tr>
        <tr><td>Effect Size</td><td class="numeric">{inference_result['effect_size']:.4g}</td></tr>
        <tr><td>95% CI Lower</td><td class="numeric">{inference_result['ci_low']:.4g}</td></tr>
        <tr><td>95% CI Upper</td><td class="numeric">{inference_result['ci_high']:.4g}</td></tr>
    </table>
    """'''
results_html_new = '''    results_html = f"""
    <table class="results-table">
        <tr><th>Metric</th><th style="text-align: right;">Value</th></tr>
        <tr>
            <td>Primary Metric<div class="annotation">{st.session_state['metric_annotation']}</div></td>
            <td class="numeric">{st.session_state['metric_col']}</td>
        </tr>
        <tr>
            <td>Test Used</td><td class="numeric">{inference_result['test_used']}</td>
        </tr>
        <tr>
            <td>p-value<div class="annotation">The probability this result could happen by pure chance if the new change actually made no difference. Below {st.session_state['alpha_used']} means we're confident it's a real effect, not luck.</div></td>
            <td class="numeric">{inference_result['p_value']:.4f}</td>
        </tr>
        <tr>
            <td>Effect Size (Lift)<div class="annotation">The actual difference in conversion rate between the two groups — the practical size of the change, positive or negative.</div></td>
            <td class="numeric">{inference_result['effect_size']:.4g}</td>
        </tr>
        <tr>
            <td>95% CI (Lower, Upper)<div class="annotation">We're 95% confident the true effect falls somewhere in this range. If this range includes zero, we can't be sure the effect is real at all.</div></td>
            <td class="numeric">[{inference_result['ci_low']:.4g}, {inference_result['ci_high']:.4g}]</td>
        </tr>
    </table>
    """'''
content = content.replace(results_html_old, results_html_new)


# 8. Impact HTML Table in Live UI
impact_html_old = '''    impact_html = f"""
    <table class="results-table">
        <tr><th>Metric</th><th style="text-align: right;">Value</th></tr>
        <tr><td>Annual Lift — Low Estimate</td><td class="numeric">${annual_lo:,.0f}</td></tr>
        <tr><td>Annual Lift — High Estimate</td><td class="numeric">${annual_hi:,.0f}</td></tr>
    </table>
    """
    st.markdown(impact_html, unsafe_allow_html=True)
    st.caption(explanation)'''
impact_html_new = '''    impact_html = f"""
    <table class="results-table">
        <tr><th>Metric</th><th style="text-align: right;">Value</th></tr>
        <tr><td>Annual Lift — Low Estimate</td><td class="numeric">${annual_lo:,.0f}</td></tr>
        <tr><td>Annual Lift — High Estimate</td><td class="numeric">${annual_hi:,.0f}</td></tr>
    </table>
    <div class="annotation">The realistic best-case and worst-case revenue outcome if this change were rolled out to all users, based on the range of uncertainty above — not a single guaranteed number.</div>
    """
    st.markdown(impact_html, unsafe_allow_html=True)
    st.caption(explanation)'''
content = content.replace(impact_html_old, impact_html_new)


# 9. Verdict HTML Table in Live UI
verdict_html_old = '''    st.markdown(f'<span class="verdict-badge">{verdict["verdict"]}</span>', unsafe_allow_html=True)
    st.write(verdict["rationale"])

    sig_html = f"""
    <table class="results-table" style="margin-top: 16px;">
        <tr><th>Metric</th><th style="text-align: right;">Value</th></tr>
        <tr><td>Statistical Significance</td><td class="numeric">{"Yes" if verdict['stat_sig'] else "No"}</td></tr>
        <tr><td>Practical Significance</td><td class="numeric">{"Yes" if verdict['practical_sig'] else "No"}</td></tr>
    </table>
    """
    st.markdown(sig_html, unsafe_allow_html=True)'''

verdict_html_new = '''    st.markdown(f'<span class="verdict-badge">{verdict["verdict"]}</span>', unsafe_allow_html=True)
    st.markdown('<div class="annotation" style="margin-bottom:12px;">This recommendation is based on statistical confidence, not just the size of the difference — a small, uncertain result is treated differently from a large, confirmed one.</div>', unsafe_allow_html=True)
    st.write(verdict["rationale"])

    sig_html = f"""
    <table class="results-table" style="margin-top: 16px;">
        <tr><th>Metric</th><th style="text-align: right;">Value</th></tr>
        <tr><td>Statistical Significance</td><td class="numeric">{"Yes" if verdict['stat_sig'] else "No"}</td></tr>
        <tr><td>Practical Significance</td><td class="numeric">{"Yes" if verdict['practical_sig'] else "No"}</td></tr>
    </table>
    """
    st.markdown(sig_html, unsafe_allow_html=True)'''

content = content.replace(verdict_html_old, verdict_html_new)


# 10. Print Friendly View and PDF Download
download_old = '''    # =================================================================
    # (8) PDF Download
    # =================================================================
    st.markdown("<hr>", unsafe_allow_html=True)
    
    try:
        with st.spinner("Preparing PDF report..."):
            pdf_bytes = generate_pdf_report(st.session_state)
        
        st.download_button(
            label="Download Full Report (PDF)",
            data=pdf_bytes,
            file_name="ab_report.pdf",
            mime="application/pdf",
            use_container_width=True
        )
    except Exception as e:
        st.error(f"Error generating PDF report: {e}")'''

download_new = '''    # =================================================================
    # (8) PDF Download & Print-Friendly View
    # =================================================================
    st.markdown("<hr>", unsafe_allow_html=True)
    
    if st.toggle("Show Print-Friendly View"):
        html_str = generate_report_html(st.session_state)
        st.markdown(html_str, unsafe_allow_html=True)
        # Hide standard Streamlit UI elements for the print view
        st.markdown("""
        <style>
            [data-testid="stSidebar"], 
            header,
            [data-testid="stHeader"],
            footer,
            .stApp > header,
            .main > div > div > div > div > hr,
            .main > div > div > div > div > div[data-testid="stVerticalBlock"] > div > div[data-testid="stVerticalBlock"] > div > div[data-testid="stText"],
            .stApp > div > div:first-child, /* This targets main container structure to hide non-markdown elements */
            .main > div > div > div > div > div[data-testid="stVerticalBlock"]:not(:last-child) { 
                display: none !important; 
            }
            @media print {
                [data-testid="stSidebar"], header, footer { display: none !important; }
            }
        </style>
        """, unsafe_allow_html=True)
        st.info("Print-Friendly View is active. Press Cmd+P to print this page. Uncheck the toggle to return to the interactive app.")
        return
        
    try:
        with st.spinner("Preparing PDF report..."):
            pdf_bytes = generate_pdf_report(st.session_state)
        
        st.download_button(
            label="Download Full Report (PDF)",
            data=pdf_bytes,
            file_name="ab_report.pdf",
            mime="application/pdf",
            use_container_width=True
        )
    except Exception as e:
        st.error(f"Error generating PDF report: {e}")'''

content = content.replace(download_old, download_new)

with open("app.py", "w") as f:
    f.write(content)
