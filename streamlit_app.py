import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import os

# Configure page config to match the light theme and academic design
st.set_page_config(
    page_title="DSE Governance & Performance Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS to style card borders, clean background, and consistent padding
st.markdown("""
<style>
    .stApp {
        background-color: #FAF9F6;
    }
    div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E5E5E5;
        border-radius: 12px;
        padding: 14px 16px;
    }
    div[data-testid="stPlotlyChart"] {
        background: #FFFFFF;
        border: 1px solid #E5E5E5;
        border-radius: 12px;
        padding: 6px;
    }
    .stAlert {
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)

# Constant MNC vs Local Color Scheme
COLORS = {"MNC": "#1F4E79", "Local": "#C55A11"}
COLOR_MAP = ["#1F4E79", "#C55A11"]

# Cache real data loading
@st.cache_data
def load_real_data():
    path = "dse_panel_clean.csv"
    if os.path.exists(path):
        df = pd.read_csv(path)
        # Ensure we clean whitespace
        df["firm_code"] = df["firm_code"].astype(str).str.strip()
        df["ownership_type"] = df["ownership_type"].astype(str).str.strip()
        df["industry"] = df["industry"].astype(str).str.strip()
        return df
    return None

# Cache synthetic data loading
@st.cache_data
def load_synthetic_data():
    # Check main synthetic user files
    paths = [
        "/content/SYNTHETIC_practice_panel_2014-2025_60_rows.csv",
        "SYNTHETIC_practice_panel_2014-2025_60_rows.csv",
        "/content/dse_panel_synthetic_2500.csv",
        "dse_panel_synthetic_2500.csv"
    ]
    for path in paths:
        if os.path.exists(path):
            df = pd.read_csv(path)
            df.columns = df.columns.str.strip().str.lower()
            return df
    return None

df_real = load_real_data()
df_synth = load_synthetic_data()

# App Headers
st.title("Corporate Governance, Capital Structure, and Firm Performance in Bangladesh")
st.markdown("""
This interactive dashboard explores how corporate governance mechanisms and capital structures explain firm performance across prominent entities on the Dhaka Stock Exchange (DSE). Comparing **Multinational Corporations (MNCs)** and **Local firms**, the application visualizes valuation, profitability, leverage, and ownership variations under dynamic filter selections.
""")

with st.expander("🔑 Click here to view Key Terms & Definitions"):
    st.markdown("""
    - **Tobin's Q:** A measure of firm value calculated as total market value divided by total asset value. A value > 1 suggests the market values the firm's assets higher than their replacement cost.
    - **ROA (%):** Return on Assets (%), calculated as (Net Income / Total Assets) * 100. It measures operational profitability.
    - **Debt-to-equity:** Ratio of total debt to shareholders' equity, reflecting leverage and capital structure risk.
    - **Liabilities-to-assets:** Total liabilities divided by total assets, indicating long-term solvency.
    - **Firm Size (ln assets):** Natural logarithm of total assets in millions, representing the relative operating scale.
    - **Sponsor/Director Ownership (%):** Percentage of shares held by sponsors and founding directors.
    - **MNC:** Multinational Corporation with major parent holdings overseas, compared against Local firms.
    """)

if df_real is None:
    st.error("⚠️ Real dataset ('dse_panel_clean.csv') not found in the path. Please upload this file to view the analysis.")
    st.stop()

# --- Sidebar Filter Controls (Applies to Real Data) ---
st.sidebar.header("⚙️ Dashboard Filters")

all_ownership = ["All"] + list(df_real["ownership_type"].unique())
selected_own = st.sidebar.selectbox("Ownership Type", all_ownership, index=0)

all_industries = sorted(df_real["industry"].dropna().unique())
selected_ind = st.sidebar.multiselect("Select Industries", all_industries, default=all_industries)

# Filter dynamic firms based on selected ownership and industry
df_temp = df_real.copy()
if selected_own != "All":
    df_temp = df_temp[df_temp["ownership_type"] == selected_own]
if selected_ind:
    df_temp = df_temp[df_temp["industry"].isin(selected_ind)]

all_firms = sorted(df_temp["firm_code"].dropna().unique())
selected_firms = st.sidebar.multiselect("Select Firms", all_firms, default=all_firms)

# Year Slider
yr_min, yr_max = int(df_real["year"].min()), int(df_real["year"].max())
selected_years = st.sidebar.slider("Year Range", yr_min, yr_max, (yr_min, yr_max))

# Global Metrics Selector
METRIC_MAP = {
    "tobins_q": "Tobin's Q",
    "roa_pct": "ROA (%)",
    "debt_to_equity": "Debt-to-equity",
    "leverage_liab_to_assets": "Liabilities-to-assets",
    "eps": "EPS (BDT)",
    "firm_size_ln_assets": "Firm Size (ln assets)"
}
selected_metric_key = st.sidebar.selectbox("Select Metric for Charts", list(METRIC_MAP.keys()), format_func=lambda x: METRIC_MAP[x])

# Apply filters systematically
d_filtered = df_real[
    (df_real["year"].between(selected_years[0], selected_years[1]))
]
if selected_own != "All":
    d_filtered = d_filtered[d_filtered["ownership_type"] == selected_own]
if selected_ind:
    d_filtered = d_filtered[d_filtered["industry"].isin(selected_ind)]
if selected_firms:
    d_filtered = d_filtered[d_filtered["firm_code"].isin(selected_firms)]
else:
    d_filtered = df_real.iloc[0:0]

# KPI Caption Helper to prevent "nan" and ensure correct metrics display
def get_kpi_comparison_caption(df_filtered, column_name, is_pct=False, precision=2):
    if df_filtered.empty:
        return "No group data available"
    sub_mnc = df_filtered[df_filtered["ownership_type"] == "MNC"][column_name].dropna()
    sub_loc = df_filtered[df_filtered["ownership_type"] == "Local"][column_name].dropna()

    has_mnc = len(sub_mnc) > 0
    has_loc = len(sub_loc) > 0

    suffix = "%" if is_pct else ""

    if has_mnc and has_loc:
        m_val = sub_mnc.mean()
        l_val = sub_loc.mean()
        diff = m_val - l_val
        return f"MNC: {m_val:.{precision}f}{suffix} vs Local: {l_val:.{precision}f}{suffix} ({diff:+.{precision}f} pp)"
    elif has_mnc:
        m_val = sub_mnc.mean()
        return f"MNC only: {m_val:.{precision}f}{suffix}"
    elif has_loc:
        l_val = sub_loc.mean()
        return f"Local only: {l_val:.{precision}f}{suffix}"
    return "No group data available"

# Tabs Definition
tabs = ["Overview", "Performance", "Capital Structure", "Ownership", "Macro Context", "Governance Preview (Example)", "Data"]
tab_ov, tab_perf, tab_cap, tab_own, tab_macro, tab_gov, tab_data = st.tabs(tabs)

# -----------------------------------------------------
# TAB 1: OVERVIEW
# -----------------------------------------------------
with tab_ov:
    st.markdown("##### Research Question: How do the overall characteristics of MNCs and Local firms compare in Bangladesh?")
    if d_filtered.empty:
        st.info("💡 No data match the selected filters. Please adjust the sidebar filters to populate the analysis panels.")
    else:
        # KPIs Layout
        kpi_cols = st.columns(4)

        # Count of firm-years
        tot_fy = len(d_filtered)
        mnc_fy = len(d_filtered[d_filtered["ownership_type"] == "MNC"])
        loc_fy = tot_fy - mnc_fy
        with kpi_cols[0]:
            st.metric("Firm-Years", tot_fy, help="Total aggregated observation years.")
            st.caption(f"MNC: {mnc_fy} | Local: {loc_fy}")

        # Average ROA (%)
        avg_roa = d_filtered["roa_pct"].mean()
        with kpi_cols[1]:
            st.metric("Avg ROA (%)", f"{avg_roa:.2f}%" if not np.isnan(avg_roa) else "N/A")
            st.caption(get_kpi_comparison_caption(d_filtered, "roa_pct", is_pct=True, precision=1))

        # Average Tobin's Q
        avg_q = d_filtered["tobins_q"].mean()
        with kpi_cols[2]:
            st.metric("Avg Tobin's Q", f"{avg_q:.2f}" if not np.isnan(avg_q) else "N/A")
            st.caption(get_kpi_comparison_caption(d_filtered, "tobins_q", is_pct=False, precision=2))

        # Average Debt-to-equity
        avg_de = d_filtered["debt_to_equity"].mean()
        with kpi_cols[3]:
            st.metric("Avg Debt-to-Equity", f"{avg_de:.3f}" if not np.isnan(avg_de) else "N/A")
            st.caption(get_kpi_comparison_caption(d_filtered, "debt_to_equity", is_pct=False, precision=3))

        st.write("")

        # Donut Chart for Sample Composition
        comp_df = d_filtered.groupby("industry")["firm_code"].nunique().reset_index(name="Firms Count")
        fig_donut = px.pie(
            comp_df, names="industry", values="Firms Count", hole=0.4,
            title="Sample Composition: Industry Sector Proportions",
            color_discrete_sequence=px.colors.qualitative.Safe
        )
        fig_donut.update_layout(template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_donut, width="stretch")
        st.caption("This donut chart displays the relative distribution of the sample firms across industrial categories. This provides structural context for industry-specific representation within our DSE cohort.")

# -----------------------------------------------------
# TAB 2: PERFORMANCE ANALYSIS
# -----------------------------------------------------
with tab_perf:
    st.markdown("##### Research Question: Do MNCs perform better than local firms across profitability and valuation benchmarks?")
    if d_filtered.empty:
        st.info("💡 No data match the selected filters. Please adjust the sidebar filters to populate the analysis panels.")
    else:
        col_p1, col_p2 = st.columns(2)

        with col_p1:
            perf_agg = d_filtered.groupby("ownership_type")[["roa_pct", "tobins_q"]].mean().reset_index()
            fig_grp = go.Figure()

            for own in ["MNC", "Local"]:
                own_row = perf_agg[perf_agg["ownership_type"] == own]
                if not own_row.empty:
                    fig_grp.add_trace(go.Bar(
                        name=own,
                        x=["ROA (%)", "Tobin's Q"],
                        y=[own_row["roa_pct"].values[0], own_row["tobins_q"].values[0]],
                        marker_color=COLORS[own],
                        text=[f"{own_row['roa_pct'].values[0]:.2f}%", f"{own_row['tobins_q'].values[0]:.2f}"],
                        textposition="auto"
                    ))

            fig_grp.update_layout(
                title="Average ROA (%) and Tobin's Q by Ownership Group",
                barmode="group",
                template="plotly_white",
                yaxis_title="Metric Value",
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig_grp, width="stretch")
            st.caption("This bar graph directly contrasts operational performance (ROA) and market performance (Tobin's Q) by firm origin. MNCs show higher average metrics in both indicators.")

        with col_p2:
            # Horizontal bar chart - ranking
            rank_df = d_filtered.groupby(["firm_code", "ownership_type"])[selected_metric_key].mean().reset_index().sort_values(selected_metric_key)
            fig_rank = px.bar(
                rank_df, x=selected_metric_key, y="firm_code", color="ownership_type",
                orientation="h", title=f"Firm Rankings by Mean {METRIC_MAP[selected_metric_key]}",
                color_discrete_map=COLORS, labels={selected_metric_key: METRIC_MAP[selected_metric_key], "firm_code": "Firm Code"}
            )
            fig_rank.update_yaxes(categoryorder="total ascending")
            fig_rank.update_layout(template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_rank, width="stretch")
            st.caption(f"This ranked horizontal layout reveals the specific order of firms based on their mean {METRIC_MAP[selected_metric_key]}. Use this visualization to identify outperformers.")

        st.markdown("--- ")
        # Line chart of selected metric over time
        show_individual = st.checkbox("Show individual firm lines on trend chart", value=False)

        if show_individual:
            trend_df = d_filtered.groupby(["year", "firm_code", "ownership_type"])[selected_metric_key].mean().reset_index()
            fig_trend = px.line(
                trend_df, x="year", y=selected_metric_key, color="firm_code", markers=True,
                title=f"{METRIC_MAP[selected_metric_key]} Trend Over Time (By Firm)",
                labels={selected_metric_key: METRIC_MAP[selected_metric_key], "year": "Year"}
            )
        else:
            trend_df = d_filtered.groupby(["year", "ownership_type"])[selected_metric_key].mean().reset_index()
            fig_trend = px.line(
                trend_df, x="year", y=selected_metric_key, color="ownership_type", markers=True,
                title=f"{METRIC_MAP[selected_metric_key]} Trend Over Time (Group Average)",
                color_discrete_map=COLORS, labels={selected_metric_key: METRIC_MAP[selected_metric_key], "year": "Year"}
            )

        fig_trend.update_xaxes(dtick=1)
        fig_trend.update_layout(template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_trend, width="stretch")
        st.caption(f"This panel highlights the annual movements in {METRIC_MAP[selected_metric_key]} from 2021 to 2025. Note that certain entities like MARICO, BERGERPBL, RENATA, OLYMPIC and WALTONHIL contain structural entry delays resulting in dynamic variance across specific years.")

# -----------------------------------------------------
# TAB 3: CAPITAL STRUCTURE
# -----------------------------------------------------
with tab_cap:
    st.markdown("##### Research Question: What is the relationship between financial leverage and firm valuation?")
    if d_filtered.empty:
        st.info("💡 No data match the selected filters. Please adjust the sidebar filters to populate the analysis panels.")
    else:
        col_c1, col_c2 = st.columns(2)

        with col_c1:
            # Scatter: debt-to-equity vs Tobin's Q with bubble size total assets and OLS
            scatter_data = d_filtered.dropna(subset=["debt_to_equity", "tobins_q", "total_assets_mn"]).copy()

            has_enough_points = len(scatter_data) >= 3
            has_multiple_de = scatter_data["debt_to_equity"].nunique() > 1 if not scatter_data.empty else False

            if has_enough_points and has_multiple_de:
                fig_scat = px.scatter(
                    scatter_data, x="debt_to_equity", y="tobins_q", color="ownership_type",
                    size="total_assets_mn", hover_data=["firm_code", "year"], trendline="ols",
                    trendline_scope="overall", trendline_color_override="#444444",
                    title="Debt-to-equity Ratio vs Tobin's Q (Bubble Size = Total Assets)",
                    color_discrete_map=COLORS, labels={"debt_to_equity": "Debt-to-equity", "tobins_q": "Tobin's Q"}
                )
            else:
                fig_scat = px.scatter(
                    scatter_data, x="debt_to_equity", y="tobins_q", color="ownership_type",
                    size="total_assets_mn", hover_data=["firm_code", "year"],
                    title="Debt-to-equity Ratio vs Tobin's Q (Bubble Size = Total Assets)",
                    color_discrete_map=COLORS, labels={"debt_to_equity": "Debt-to-equity", "tobins_q": "Tobin's Q"}
                )
            fig_scat.update_layout(template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_scat, width="stretch")
            st.caption("This scatterplot examines the effect of capital structures on market premium. The bubble size represents asset size. The OLS trend line indicates the overall directional relationship between leverage and valuation.")

        with col_c2:
            # Box Plot of Debt-to-equity by Industry
            fig_box_ind = px.box(
                d_filtered, x="industry", y="debt_to_equity", color="ownership_type",
                title="Debt-to-equity Distribution Across Industries",
                color_discrete_map=COLORS, labels={"industry": "Industry", "debt_to_equity": "Debt-to-equity"}
            )
            fig_box_ind.update_layout(template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_box_ind, width="stretch")
            st.caption("This boxplot compares the variation of the debt-to-equity ratio across different sectors to control for industry-specific financing norms.")

# -----------------------------------------------------
# TAB 4: OWNERSHIP STRUCT
# -----------------------------------------------------
with tab_own:
    st.markdown("##### Research Question: How do ownership configurations correlate with investor valuations on the exchange?")
    if d_filtered.empty:
        st.info("💡 No data match the selected filters. Please adjust the sidebar filters to populate the analysis panels.")
    else:
        col_o1, col_o2 = st.columns(2)

        with col_o1:
            # Stacked horizontal bar chart of ownership composition by firm
            own_vars = ["sponsor_director_pct_2026", "institute_pct_2026", "foreign_pct_2026", "public_pct_2026"]
            own_labels = ["Sponsor/Director", "Institutional", "Foreign", "Public"]

            firm_own = d_filtered.groupby("firm_code")[own_vars].mean().reset_index()

            fig_stack = go.Figure()
            colors_palette = ["#1F4E79", "#809B9B", "#C55A11", "#D1A153"]
            for var, label, col_color in zip(own_vars, own_labels, colors_palette):
                fig_stack.add_trace(go.Bar(
                    name=label, y=firm_own["firm_code"], x=firm_own[var],
                    orientation="h", marker_color=col_color
                ))
            fig_stack.update_layout(
                title="Ownership Distribution Mix per Firm",
                barmode="stack", template="plotly_white",
                xaxis_title="Shareholding percentage (%)", yaxis_title="Firm Code",
                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig_stack, width="stretch")
            st.caption("Note: Ownership values represent a snapshot applied consistently across all years. This chart highlights the structural control configurations of the firms, revealing distinct foreign and sponsor concentrations.")

        with col_o2:
            # Scatter: Sponsor/Director % vs Tobin's Q
            own_scat_data = d_filtered.dropna(subset=["sponsor_director_pct_2026", "tobins_q"]).copy()

            has_enough_own = len(own_scat_data) >= 3
            has_multiple_own = own_scat_data["sponsor_director_pct_2026"].nunique() > 1 if not own_scat_data.empty else False

            if has_enough_own and has_multiple_own:
                fig_own_scat = px.scatter(
                    own_scat_data, x="sponsor_director_pct_2026", y="tobins_q", color="ownership_type",
                    hover_data=["firm_code", "year"], title="Sponsor/Director Ownership vs Tobin's Q",
                    color_discrete_map=COLORS, labels={"sponsor_director_pct_2026": "Sponsor/Director Ownership (%)", "tobins_q": "Tobin's Q"}
                )
                fig_own_scat.update_layout(template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig_own_scat, width="stretch")

                own_corr = own_scat_data[["sponsor_director_pct_2026", "tobins_q"]].corr().iloc[0, 1]
                st.caption(f"This scatterplot plots sponsor control against market premium (Tobin's Q). Higher values of sponsor ownership are visibly clustered with MNCs. The Pearson correlation coefficient under the active filters is {own_corr:.2f}.")
            else:
                st.info("Select a broader set of firms to plot Sponsor Ownership vs Tobin's Q.")

# -----------------------------------------------------
# TAB 5: MACRO CONTEXT
# -----------------------------------------------------
with tab_macro:
    st.markdown("##### Research Question: What was the macroeconomic climate in Bangladesh during the study period (2021-2025)?")

    macro_cols = ["gdp_growth_pct", "inflation_pct", "lending_interest_rate_pct", "unemployment_pct"]
    macro_cols = [c for c in macro_cols if c in df_real.columns]
    if not macro_cols:
        st.info("Macro columns are missing from dse_panel_clean.csv, so this chart can't be drawn.")
    else:
        macro_df = (df_real[df_real["year"].between(selected_years[0], selected_years[1])]
                    .groupby("year")[macro_cols].first().reset_index())

        INDICATOR_MAP = {
            "gdp_growth_pct": "GDP Growth (%)",
            "inflation_pct": "Inflation (%)",
            "lending_interest_rate_pct": "Lending Interest Rate (%)",
            "unemployment_pct": "Unemployment (%)"
        }

        # Dynamically map the columns that actually exist
        mapped_cols = {c: INDICATOR_MAP[c] for c in macro_cols if c in INDICATOR_MAP}
        macro_melted = macro_df.melt(id_vars="year", value_vars=list(mapped_cols.keys()), var_name="Indicator", value_name="Value")
        macro_melted["Indicator"] = macro_melted["Indicator"].map(mapped_cols)

        fig_mac = px.line(
            macro_melted, x="year", y="Value", color="Indicator", markers=True,
            title="Bangladesh Macroeconomic Indicators (World Bank Data)",
            labels={"Value": "Percentage (%)", "year": "Year"}
        )
        fig_mac.update_xaxes(dtick=1)
        fig_mac.update_layout(template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_mac, width="stretch")
        st.caption("This chart plots critical economic indicators over the 2021-2025 timeframe. It represents the external economic framework which directly shapes firm capital constraints and profitability levels.")

# -----------------------------------------------------
# TAB 6: GOVERNANCE PREVIEW (SYNTHETIC DATA ONLY)
# -----------------------------------------------------
with tab_gov:
    st.warning("⚠️ Example only - synthetic dataset active.")
    st.markdown("##### Preview Question: How will board composition characteristics relate to profitability and corporate valuation once data collection is finalized?")

    if df_synth is None:
        st.info("Note: The synthetic governance data file is currently missing. This tab remains disabled until a synthetic file (e.g. 'dse_panel_synthetic_2500.csv') is provided.")
    else:
        if "sector" not in df_synth.columns and "industry" in df_synth.columns:
            df_synth["sector"] = df_synth["industry"]
        if "sector" not in df_synth.columns:
            df_synth["sector"] = "General"

        syn_cols = df_synth.columns
        board_size_col = "board_size" if "board_size" in syn_cols else ("board_size_pct" if "board_size_pct" in syn_cols else None)
        board_ind_col = "board_independence_pct" if "board_independence_pct" in syn_cols else ("board_independence" if "board_independence" in syn_cols else None)
        big4_col = "big4_auditor" if "big4_auditor" in syn_cols else ("big4" if "big4" in syn_cols else None)
        roa_col = "roa_pct" if "roa_pct" in syn_cols else ("roa" if "roa" in syn_cols else None)
        q_col = "tobins_q" if "tobins_q" in syn_cols else ("q" if "q" in syn_cols else None)

        col_g1, col_g2 = st.columns(2)

        with col_g1:
            # Bar: average board size and board independence by sector
            agg_dict = {}
            if board_size_col:
                agg_dict[board_size_col] = "mean"
            if board_ind_col:
                agg_dict[board_ind_col] = "mean"

            if len(agg_dict) > 0:
                gov_sec = df_synth.groupby("sector").agg(agg_dict).reset_index()
                fig_gov_bar = go.Figure()

                if board_size_col in gov_sec.columns:
                    fig_gov_bar.add_trace(go.Bar(
                        name="Board Size", x=gov_sec["sector"], y=gov_sec[board_size_col],
                        marker_color="#7F7F7F"
                    ))
                if board_ind_col in gov_sec.columns:
                    y_vals = gov_sec[board_ind_col]
                    if y_vals.max() <= 1.0:
                        y_vals = y_vals * 100
                    fig_gov_bar.add_trace(go.Bar(
                        name="Board Independence (%)", x=gov_sec["sector"], y=y_vals,
                        marker_color="#BFBFBF"
                    ))
                fig_gov_bar.update_layout(
                    title="Synthetic Board Size & Independence by Sector",
                    barmode="group", template="plotly_white",
                    yaxis_title="Metric Values", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_gov_bar, width="stretch")
            else:
                st.info("Board metrics are missing from synthetic data.")
            st.caption("This mockup bar graph demonstrates how future results will contrast board sizes and independent oversight shares across sectors.")

        with col_g2:
            # Scatter: board independence % vs Tobin's Q
            if board_ind_col and q_col:
                scat_df = df_synth.dropna(subset=[board_ind_col, q_col]).copy()
                if scat_df[board_ind_col].max() <= 1.0:
                    scat_df[board_ind_col] = scat_df[board_ind_col] * 100
                fig_gov_scat = px.scatter(
                    scat_df, x=board_ind_col, y=q_col, color="sector",
                    title="Synthetic Board Independence (%) vs Tobin's Q",
                    labels={board_ind_col: "Board Independence (%)", q_col: "Tobin's Q"}
                )
                fig_gov_scat.update_layout(template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig_gov_scat, width="stretch")
            else:
                st.info("Oversight details are unavailable for scatter visualization.")
            st.caption("This mockup scatter plot visualizes the theoretical correlation between board oversight independence and market valuations.")

        st.markdown("--- ")
        # Bar: Big 4 auditor vs non-Big 4 - average ROA (%) scaled to actual percentages
        if big4_col and roa_col:
            gov_aud = df_synth.groupby(big4_col)[roa_col].mean().reset_index()
            gov_aud["big4_label"] = gov_aud[big4_col].map({1: "Big 4 Auditor", 0: "Non-Big 4 Auditor", True: "Big 4 Auditor", False: "Non-Big 4 Auditor"})
            if gov_aud["big4_label"].isna().all():
                gov_aud["big4_label"] = gov_aud[big4_col].astype(str)

            # Ensure ROA is represented as raw percentage values
            if gov_aud[roa_col].max() <= 1.0:
                gov_aud["roa_display"] = gov_aud[roa_col] * 100
            else:
                gov_aud["roa_display"] = gov_aud[roa_col]

            fig_aud = px.bar(
                gov_aud, x="big4_label", y="roa_display",
                color="big4_label", title="Synthetic Audit Quality vs Average ROA (%)",
                color_discrete_sequence=["#7F7F7F", "#BFBFBF"],
                labels={"roa_display": "ROA (%)", "big4_label": "Audit Class"}
            )
            fig_aud.update_layout(template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', showlegend=False)
            st.plotly_chart(fig_aud, width="stretch")
        else:
            st.info("Auditor metadata is unavailable in synthetic dataset.")
        st.caption("This hypothetical graph serves to preview how auditor choice (Big 4 vs local) aligns with operational profitability outcomes.")

# -----------------------------------------------------
# TAB 7: DATA REFERENCE TABLE
# -----------------------------------------------------
with tab_data:
    st.markdown("##### Dataset Explorer")

    # If d_filtered is empty, display st.info instead of an empty layout and hide download
    if d_filtered.empty:
        st.info("💡 No data match the selected filters. Please adjust the sidebar filters to inspect dataset records.")
    else:
        # Drop synthetic-specific metrics and display real data safely
        view_df = d_filtered.copy()
        st.dataframe(view_df, use_container_width=True)

        # Download Button
        csv_data = view_df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Download Filtered Dataset (CSV)",
            data=csv_data,
            file_name="filtered_dse_governance_data.csv",
            mime="text/csv"
        )
    st.caption("Sources: stockanalysis.com (S&P Global Market Intelligence), AmarStock, World Bank.")
