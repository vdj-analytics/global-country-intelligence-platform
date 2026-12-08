# Manage the user interface using Streamlit (the form, and the display of tables and results).

import time
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
import re

try:
    from agent_app.agent_logic import get_db_connection, get_llm_client, get_schema_description
except ModuleNotFoundError:
    from agent_logic import get_db_connection, get_llm_client, get_schema_description
try:
    from agent_app.auth import check_password
except ModuleNotFoundError:
    from auth import check_password


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "country_analytics.duckdb"
MANIFEST_PATH = BASE_DIR / "global_country_intelligence_dbt" / "target" / "manifest.json"

# Streamlit page configuration
st.set_page_config(
    page_title="Expatriation Advisor - AI Agent",
    page_icon="🌍",
    layout="wide",
)

# Stop rendering the app until the user is authenticated
if not check_password():
    st.stop()


st.markdown(
    """
    <style>
    /* Masque la barre décorative arc-en-ciel tout en haut */
    [data-testid="stDecoration"] { display: none; }

    /* Coins plus doux et ombre légère sur les cartes bordées (KPI #1) */
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 14px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.06);
    }

    /* Boutons de la sidebar plus modernes */
    section[data-testid="stSidebar"] button {
        border-radius: 10px;
        font-weight: 500;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🌍 AI Expatriation Advisor")
st.caption("Helps you determine which country is best for you based on multiple data points (economic, financial, governance, security, environment).")

if "last_result" not in st.session_state:
    st.session_state["last_result"] = None

with st.sidebar:
    st.header("⚙️ Configuration & Filters")
    selected_provider = st.selectbox(
        "Select LLM Provider:",
        ["Groq (GPT-OSS 120B)", "Google Gemini (Hydrogen)"],
    )

    if "prompt_input" not in st.session_state:
        st.session_state.prompt_input = "I'm searching for the safest country in the world."

    st.markdown("**Quick prompts:**")

    col_p1, col_p2 = st.columns(2)
    if col_p1.button("💰 Economic Health", width='stretch'):
        st.session_state.prompt_input = (
            "Top 10 countries with the best overall economic health, combining all relevant economic indicators."
        )
    if col_p2.button("💼 Employment & GDP", width='stretch'):
        st.session_state.prompt_input = (
            "Top 10 countries with the lowest unemployment rate and highest GDP per capita."
        )
    col_p3, col_p4 = st.columns(2)
    if col_p3.button("🛡️ Safety", width='stretch'):
        st.session_state.prompt_input = (
            "Top 10 safest countries in the world based on societal safety and security."
        )
    if col_p4.button("⚖️ Governance", width='stretch'):
        st.session_state.prompt_input = (
            "Top 15 countries with the lowest corruption."
        )
    col_p5, col_p6 = st.columns(2)
    if col_p5.button("🌱 Environment", width='stretch'):
        st.session_state.prompt_input = (
            "Top 15 countries least vulnerable to climate change."
        )
    if col_p6.button("❤️ Health", width='stretch'):
        st.session_state.prompt_input = (
            "Top 10 countries with the highest life expectancy."
        )

    user_prompt = st.text_area(
        "Describe your relocation project:",
        key="prompt_input",
        height=110,
    )
    run_btn = st.button("🚀 Run Recommendation", type="primary", width='stretch')

if run_btn and user_prompt.strip():
    try:
        with st.status("Analyzing your relocation project...", expanded=True) as status:
            st.write("1. Loading database schema & rules...")
            schema_context = get_schema_description(MANIFEST_PATH)

            st.write(f"2. Generating SQL query via **{selected_provider}**...")
            llm = get_llm_client(selected_provider)
            t0 = time.perf_counter()
            sql_query = llm.generate_sql(user_prompt, schema_context)
            t1 = time.perf_counter()

            st.write("3. Running query against our database...")
            conn = get_db_connection(DB_PATH)
            try:
                df_result = conn.execute(sql_query).df()
            finally:
                conn.close()
            t2 = time.perf_counter()

            llm_ms = (t1 - t0) * 1000
            db_ms = (t2 - t1) * 1000
            total_s = t2 - t0

            st.session_state["last_result"] = {
                "df_result": df_result,
                "sql_query": sql_query,
                "llm_ms": llm_ms,
                "db_ms": db_ms,
                "total_s": total_s,
            }

            status.update(
                label=f"Done in {total_s:.2f}s (LLM: {llm_ms:.0f} ms · DuckDB: {db_ms:.0f} ms)",
                state="complete",
                expanded=False,
            )

    except Exception as exc:  
        st.error(f"An error occurred during execution: {type(exc).__name__}: {exc}")
        if exc.__cause__ is not None:
            st.caption(f"Cause : {type(exc.__cause__).__name__}: {exc.__cause__}")

# Affichage persistant des résultats (survit aux interactions sur les selectbox)
res = st.session_state.get("last_result")
if res is not None:
    df_result = res["df_result"]
    sql_query = res["sql_query"]
    llm_ms = res["llm_ms"]
    db_ms = res["db_ms"]
    total_s = res["total_s"]

    if df_result.empty:
        st.warning("Aucune ligne retournée pour cette requête.")

        with st.expander("💻 Requête SQL & Performances", expanded=True):
            st.code(sql_query, language="sql")

    else:
        top_row = df_result.iloc[0]

        country_col = next(
            (c for c in ["country_name", "country", "name"] if c in df_result.columns),
            df_result.columns[0],
        )
        numeric_cols = df_result.select_dtypes(include="number").columns.tolist()
        score_cols = [c for c in numeric_cols if c != "metric_year"] or numeric_cols

        top_country = top_row[country_col]
        primary_metric = score_cols[0] if score_cols else None

        with st.container(border=True):
            st.caption("🏆 BEST MATCH BASED ON YOUR CRITERIA")
            k1, k2, k3 = st.columns([2, 2, 1])

            with k1:
                st.markdown(f"### {top_country}")
                if "region" in df_result.columns and pd.notna(top_row["region"]):
                    st.write(f"📍 Région : **{top_row['region']}**")
                elif "country_code" in df_result.columns and pd.notna(top_row["country_code"]):
                    st.write(f"🌐 Code : **{top_row['country_code']}**")

            with k2:
                if primary_metric is not None:
                    val = top_row[primary_metric]
                    formatted_val = (
                        f"{val:,.2f}" if isinstance(val, float) else f"{val:,}"
                    )
                    clean_label = primary_metric.replace("_", " ").title()
                    st.metric(label=clean_label, value=formatted_val)

            with k3:
                st.metric(label="Rank", value="#1")
                if "metric_year" in df_result.columns and pd.notna(top_row["metric_year"]):
                    st.caption(f"Année : {int(top_row['metric_year'])}")

        st.divider()

        tab_res, tab_sql = st.tabs(["📊 Full ranking & chart", "💻 Technical request"])

        with tab_res:
            st.dataframe(df_result, width='stretch', hide_index=True)

            if score_cols:
                selected_metric = st.selectbox(
                    "Compare countries based on the metric: ",
                    score_cols,
                    key="bar_metric_select",
                    format_func=lambda col: col.replace("_", " ").title(),
                )
                chart_df = df_result.set_index(country_col)[selected_metric]
                st.bar_chart(chart_df)

            if "country_code" in df_result.columns:
                loc_col = "country_code"
                loc_mode = "ISO-3"
            elif country_col in df_result.columns:
                loc_col = country_col
                loc_mode = "country names"
            else:
                loc_col = None
                loc_mode = None

            if loc_col and score_cols:
                map_metric = st.selectbox(
                    "Metric displayed on the map:",
                    score_cols,
                    key="map_metric_select",
                    format_func=lambda col: col.replace("_", " ").title(),
                )

                hover_cols = [
                    c for c in [country_col, "region", "metric_year"]
                    if c in df_result.columns and c != loc_col
                ]

                fig_map = px.choropleth(
                    df_result,
                    locations=loc_col,
                    locationmode=loc_mode,
                    color=map_metric,
                    hover_name=country_col if country_col in df_result.columns else loc_col,
                    hover_data=hover_cols,
                    color_continuous_scale="Tealgrn",
                    title=f"{map_metric.replace('_', ' ').title()} par pays",
                )
                fig_map.update_layout(
                    margin=dict(l=0, r=0, t=40, b=0),
                    geo=dict(showframe=False, showcoastlines=True, projection_type="natural earth"),
                )
                st.plotly_chart(fig_map, width='stretch')
            else:
                st.info("Ajoute une colonne pays (`country_code` ou `country_name`) et une métrique numérique pour afficher la carte.")

        with tab_sql:
            st.code(sql_query, language="sql")

            total_ms = total_s * 1000
            m1, m2, m3 = st.columns(3)
            m1.metric("LLM SQL Generation", f"{llm_ms / 1000:.2f} s" if llm_ms >= 1000 else f"{llm_ms:.0f} ms")
            m2.metric("DuckDB Execution", f"{db_ms:.0f} ms")
            m3.metric("Total Response Time", f"{total_ms / 1000:.2f} s" if total_ms >= 1000 else f"{total_ms:.0f} ms")