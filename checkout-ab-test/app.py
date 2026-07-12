"""Streamlit Application for A/B Testing Analysis.

Imports *only* from ``ab_engine`` — no statistics logic is duplicated here.
All column names come from the UI's column-mapping step (never hardcoded).
"""

import pandas as pd
# pyrefly: ignore [missing-import]
import streamlit as st

from ab_engine import check_srm, detect_metric_type, run_inference, plot_distributions


# ---------------------------------------------------------------------------
# Helper: derive a Ship / Do Not Ship / Ship with Monitoring verdict
# ---------------------------------------------------------------------------

def _compute_verdict(result: dict, alpha: float) -> dict:
    """Return a verdict dict with keys: verdict, rationale, stat_sig, practical_sig."""
    p = result["p_value"]
    ci_lo = result["ci_low"]
    ci_hi = result["ci_high"]
    effect = result["effect_size"]
    disagree = result.get("tests_disagree", False)

    stat_sig = p < alpha
    positive = effect > 0
    ci_excludes_zero = (ci_lo > 0) or (ci_hi < 0)

    # Negative significant effect → definite Do Not Ship
    if stat_sig and not positive:
        return dict(
            verdict="🔴 Do Not Ship",
            rationale=(
                f"Statistically significant (p = {p:.4f} < α = {alpha}), but the "
                f"effect is **negative** ({effect:+.4g}). The treatment hurts the metric."
            ),
            stat_sig=True,
            practical_sig=False,
        )

    # Not significant → cannot reject the null
    if not stat_sig:
        return dict(
            verdict="🔴 Do Not Ship",
            rationale=(
                f"NOT statistically significant (p = {p:.4f} ≥ α = {alpha}). "
                "Cannot reject the null hypothesis — insufficient evidence of a real effect."
            ),
            stat_sig=False,
            practical_sig=False,
        )

    # Significant + positive but CI still touches zero → borderline
    if stat_sig and positive and not ci_excludes_zero:
        return dict(
            verdict="🟡 Ship with Monitoring",
            rationale=(
                f"Statistically significant (p = {p:.4f} < α = {alpha}), but the "
                f"95 % CI [{ci_lo:+.4g}, {ci_hi:+.4g}] includes zero — the true "
                "effect may be negligible. Monitor closely post-launch."
            ),
            stat_sig=True,
            practical_sig=False,
        )

    # Significant + positive + CI excludes zero but tests disagree → caution
    if disagree:
        return dict(
            verdict="🟡 Ship with Monitoring",
            rationale=(
                f"Statistically significant (p = {p:.4f} < α = {alpha}), but "
                "Welch's t-test and Mann-Whitney U **disagree** on significance. "
                "Ship with enhanced monitoring and re-evaluate after more data."
            ),
            stat_sig=True,
            practical_sig=True,
        )

    # Clear winner
    return dict(
        verdict="🟢 Ship",
        rationale=(
            f"Statistically significant (p = {p:.4f} < α = {alpha}) with a "
            f"positive effect ({effect:+.4g}). The entire 95 % CI "
            f"[{ci_lo:+.4g}, {ci_hi:+.4g}] is above zero, confirming "
            "practical significance."
        ),
        stat_sig=True,
        practical_sig=True,
    )


# ---------------------------------------------------------------------------
# Main Streamlit app
# ---------------------------------------------------------------------------

def main():
    st.set_page_config(
        page_title="A/B Testing Analysis Suite",
        page_icon="📊",
        layout="wide",
    )

    st.title("📊 A/B Testing Analysis Suite")
    st.caption(
        "A rigorous, UI-agnostic statistical framework for analysing your experiment data. "
        "All computations are powered by `ab_engine`."
    )

    # =================================================================
    # (3) Sidebar — experiment parameters with sensible defaults
    # =================================================================
    with st.sidebar:
        st.header("⚙️ Experiment Parameters")

        alpha = st.slider(
            "Significance level (α)",
            min_value=0.01,
            max_value=0.20,
            value=0.05,
            step=0.01,
        )
        power = st.slider(
            "Statistical power (1 − β)",
            min_value=0.50,
            max_value=0.99,
            value=0.80,
            step=0.01,
        )

        st.divider()
        st.subheader("SRM Settings")

        control_pct = st.number_input(
            "Control allocation (%)",
            min_value=1,
            max_value=99,
            value=50,
            step=1,
        )
        treatment_pct = 100 - control_pct
        st.caption(
            f"Expected split: **{control_pct}%** control / **{treatment_pct}%** treatment"
        )

        srm_threshold = st.slider(
            "SRM p-value threshold",
            min_value=0.001,
            max_value=0.10,
            value=0.01,
            step=0.001,
            format="%.3f",
        )

    # =================================================================
    # (1) File upload + data preview
    # =================================================================
    uploaded_file = st.file_uploader(
        "Upload your experiment CSV",
        type=["csv"],
        help="Each row should represent one user / session / observation.",
    )

    if uploaded_file is None:
        st.info("👆 Upload a CSV file to get started.")
        return

    data = pd.read_csv(uploaded_file)

    with st.expander("📋 Data Preview", expanded=True):
        st.dataframe(data.head(20), use_container_width=True)
        st.caption(f"**{data.shape[0]:,}** rows × **{data.shape[1]}** columns")

    # =================================================================
    # (2) Column-mapping dropdowns (populated from actual columns)
    # =================================================================
    st.subheader("🗂️ Column Mapping")

    columns = list(data.columns)

    map_c1, map_c2 = st.columns(2)
    with map_c1:
        group_col = st.selectbox(
            "Group column",
            columns,
            help="Column that identifies control vs treatment.",
        )
    with map_c2:
        metric_options = [c for c in columns if c != group_col]
        metric_col = st.selectbox(
            "Metric column",
            metric_options,
            help="The numeric metric you want to compare across groups.",
        )

    # Let the user pick which value is control / treatment
    unique_groups = sorted(data[group_col].dropna().unique().tolist(), key=str)

    if len(unique_groups) < 2:
        st.error("The group column must contain at least **2 unique values**.")
        return

    val_c1, val_c2 = st.columns(2)
    with val_c1:
        control_value = st.selectbox("Control group value", unique_groups, index=0)
    with val_c2:
        treatment_opts = [g for g in unique_groups if g != control_value]
        treatment_value = st.selectbox("Treatment group value", treatment_opts, index=0)

    # Validate that the metric column is numeric
    if not pd.api.types.is_numeric_dtype(data[metric_col]):
        st.error(
            f"Metric column **{metric_col}** is not numeric. "
            "Please select a numeric column."
        )
        return

    # =================================================================
    # (4) "Run Analysis" button
    # =================================================================
    st.divider()

    if st.button("🚀 Run Analysis", type="primary", use_container_width=True):

        # ---- Data Cleaning (landing_page mismatch) -------------------
        if "landing_page" in data.columns:
            mismatch_mask = (
                ((data[group_col] == control_value) & (data["landing_page"] == "new_page")) |
                ((data[group_col] == treatment_value) & (data["landing_page"] == "old_page"))
            )
            num_removed = mismatch_mask.sum()
            if num_removed > 0:
                data = data[~mismatch_mask]
                st.info(
                    f"🧹 **Data Cleaning:** Removed **{num_removed:,}** rows with "
                    f"mismatched `{group_col}` and `landing_page` assignments."
                )

        control_series = data.loc[data[group_col] == control_value, metric_col].dropna()
        variant_series = data.loc[data[group_col] == treatment_value, metric_col].dropna()

        if len(control_series) == 0 or len(variant_series) == 0:
            st.error("One or both groups have no data after filtering. Check your column mapping.")
            return

        # ---- SRM check (must pass before inference) -------------------
        group_counts = {
            str(control_value): len(control_series),
            str(treatment_value): len(variant_series),
        }
        expected_ratio = {
            str(control_value): control_pct / 100.0,
            str(treatment_value): treatment_pct / 100.0,
        }
        srm_result = check_srm(group_counts, expected_ratio, threshold=srm_threshold)

        # Persist to session state
        st.session_state["srm_result"] = srm_result

        if not srm_result["passed"]:
            # SRM failed — stop here, don't run inference
            st.session_state["analysis_complete"] = False
        else:
            # ---- Auto-detect metric type ------------------------------
            combined = pd.concat([control_series, variant_series])
            metric_type = detect_metric_type(combined)

            # ---- Inference -------------------------------------------
            inference_result = run_inference(control_series, variant_series, metric_type, alpha=alpha)

            # ---- Visualisation ----------------------------------------
            fig = plot_distributions(control_series, variant_series, metric_name=metric_col, metric_type=metric_type)

            # ---- Verdict ---------------------------------------------
            verdict = _compute_verdict(inference_result, alpha)

            # Persist everything
            st.session_state["metric_type"] = metric_type
            st.session_state["inference_result"] = inference_result
            st.session_state["fig"] = fig
            st.session_state["verdict"] = verdict
            st.session_state["control_n"] = len(control_series)
            st.session_state["variant_n"] = len(variant_series)
            st.session_state["alpha_used"] = alpha
            st.session_state["analysis_complete"] = True

    # =================================================================
    # Display persisted results (survives Streamlit re-runs)
    # =================================================================
    if "srm_result" not in st.session_state:
        return

    srm_result = st.session_state["srm_result"]

    # ---- SRM result display ------------------------------------------
    st.subheader("🔍 Sample Ratio Mismatch (SRM) Check")

    srm_c1, srm_c2 = st.columns([3, 1])
    with srm_c1:
        if srm_result["passed"]:
            st.success(f"✅ {srm_result['message']}")
        else:
            st.error(f"🛑 **STOP** — {srm_result['message']}")
            st.error(
                "Analysis **cannot proceed**. A Sample Ratio Mismatch indicates a "
                "data-collection or randomisation issue. Investigate your assignment "
                "mechanism before drawing any conclusions from this experiment."
            )
    with srm_c2:
        st.metric("SRM p-value", f"{srm_result['p_value']:.4g}")
        st.metric("χ² statistic", f"{srm_result['chi2_stat']:.4g}")

    # If SRM failed, stop rendering
    if not st.session_state.get("analysis_complete", False):
        return

    # =================================================================
    # (5) Results section
    # =================================================================
    inference_result = st.session_state["inference_result"]
    metric_type = st.session_state["metric_type"]

    st.divider()
    st.subheader("📊 Statistical Results")

    # Which test was auto-selected and why
    st.info(
        f"**Auto-detected metric type:** `{metric_type}` — "
        f"{inference_result['reasoning']}"
    )

    # Key metrics
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("p-value", f"{inference_result['p_value']:.4g}")
    m2.metric("Effect Size", f"{inference_result['effect_size']:+.4g}")
    m3.metric("95 % CI Lower", f"{inference_result['ci_low']:+.4g}")
    m4.metric("95 % CI Upper", f"{inference_result['ci_high']:+.4g}")

    info_c1, info_c2, info_c3 = st.columns(3)
    info_c1.metric("Test Used", inference_result["test_used"])
    info_c2.metric("Control N", f"{st.session_state['control_n']:,}")
    info_c3.metric("Variant N", f"{st.session_state['variant_n']:,}")

    if inference_result.get("tests_disagree"):
        st.warning(
            "⚠️ Welch's t-test and Mann-Whitney U test **disagree** on "
            f"statistical significance (α = {st.session_state['alpha_used']}). Interpret with caution."
        )

    # Distribution plot
    st.pyplot(st.session_state["fig"])

    # =================================================================
    # (6) Business Impact Calculator
    # =================================================================
    st.divider()
    st.subheader("💰 Business Impact Calculator")
    st.caption("Estimate annual revenue impact based on the confidence interval — not a point estimate.")

    biz_c1, biz_c2 = st.columns(2)
    with biz_c1:
        rev_per_conv = st.number_input(
            "Revenue per conversion ($)",
            min_value=0.01,
            value=10.00,
            step=0.50,
            format="%.2f",
            help="Average revenue generated per conversion event.",
        )
    with biz_c2:
        monthly_traffic = st.number_input(
            "Monthly traffic (users / sessions)",
            min_value=1,
            value=100_000,
            step=1_000,
            help="Total monthly users or sessions exposed to the experiment.",
        )

    ci_lo = inference_result["ci_low"]
    ci_hi = inference_result["ci_high"]

    if metric_type == "binary":
        # CI is on the difference in proportions
        # Additional conversions = CI bound × traffic
        annual_lo = ci_lo * monthly_traffic * rev_per_conv * 12
        annual_hi = ci_hi * monthly_traffic * rev_per_conv * 12
        explanation = (
            f"For a **binary** metric the CI represents the difference in conversion "
            f"rates.  Multiplied by {monthly_traffic:,} monthly users × "
            f"${rev_per_conv:.2f} per conversion × 12 months."
        )
    else:
        # CI is on the difference in means (already in $ or metric units)
        annual_lo = ci_lo * monthly_traffic * 12
        annual_hi = ci_hi * monthly_traffic * 12
        explanation = (
            f"For a **continuous** metric the CI represents the mean difference "
            f"per user.  Multiplied by {monthly_traffic:,} monthly users × 12 months."
        )

    lift_c1, lift_c2 = st.columns(2)
    with lift_c1:
        color = "normal" if annual_lo >= 0 else "inverse"
        st.metric(
            "Annual Lift — Low Estimate",
            f"${annual_lo:,.0f}",
            delta=f"{'Gain' if annual_lo >= 0 else 'Loss'} (CI lower bound)",
            delta_color=color,
        )
    with lift_c2:
        color = "normal" if annual_hi >= 0 else "inverse"
        st.metric(
            "Annual Lift — High Estimate",
            f"${annual_hi:,.0f}",
            delta=f"{'Gain' if annual_hi >= 0 else 'Loss'} (CI upper bound)",
            delta_color=color,
        )

    st.caption(explanation)

    if annual_lo < 0 < annual_hi:
        st.warning(
            "⚠️ The confidence interval spans both positive and negative revenue "
            "impact — the treatment could help **or** hurt the bottom line."
        )

    # =================================================================
    # (7) Ship Verdict
    # =================================================================
    st.divider()
    st.subheader("🚦 Recommendation")

    verdict = st.session_state["verdict"]
    verdict_text = verdict["verdict"]

    if "Do Not Ship" in verdict_text:
        st.error(f"### {verdict_text}")
    elif "Monitoring" in verdict_text:
        st.warning(f"### {verdict_text}")
    else:
        st.success(f"### {verdict_text}")

    st.write(verdict["rationale"])

    sig_c1, sig_c2 = st.columns(2)
    sig_c1.metric(
        "Statistical Significance",
        "Yes ✅" if verdict["stat_sig"] else "No ❌",
    )
    sig_c2.metric(
        "Practical Significance",
        "Yes ✅" if verdict["practical_sig"] else "No ❌",
    )


if __name__ == "__main__":
    main()
