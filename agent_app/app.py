# Manage the user interface using Streamlit (the form, and the display of tables and results).

import streamlit as st
import duckdb
import pandas as pd
import time
import traceback
import plotly.express as px
from pathlib import Path
from agent_logic import get_db_connection, get_schema_description, get_llm_client

DB_PATH = "../country_analytics.duckdb"

# Streamlit page configuration
st.set_page_config(
    page_title="Expatriation Advisor - AI Agent",
    page_icon="🌍",
    layout="wide"
)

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
st.caption("Compare LLM providers on Text-to-SQL over DuckDB & dbt mart models.")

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
    if col_p1.button("🛡️ Safest", use_container_width=True):
        st.session_state.prompt_input = "I'm searching for the safest country in the world."
    if col_p2.button("📈 Best GDP", use_container_width=True):
        st.session_state.prompt_input = "Top 5 countries with highest GDP per capita and low unemployment."
    if col_p1.button("❤️ Health", use_container_width=True):
        st.session_state.prompt_input = "Top 10 countries with the highest life expectancy."
    if col_p2.button("💼 Best employment", use_container_width=True):
        st.session_state.prompt_input = "Top 5 countries with the lowest unemployment rate."

    user_prompt = st.text_area(
        "Describe your relocation project:",
        key="prompt_input",
        height=110,
    )
    run_btn = st.button("🚀 Run Recommendation", type="primary", use_container_width=True)

if run_btn and user_prompt.strip():
    try:
        with st.status("Analyzing your relocation project...", expanded=True) as status:
            st.write("1. Loading database schema & rules...")
            schema_context = get_schema_description()

            st.write(f"2. Generating SQL query via **{selected_provider}**...")
            llm = get_llm_client(selected_provider)
            t0 = time.perf_counter()
            sql_query = llm.generate_sql(user_prompt, schema_context)
            t1 = time.perf_counter()

            st.write("3. Running query against our database...")
            conn = get_db_connection()
            df_result = conn.execute(sql_query).df()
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
        st.error(f"An error occurred during execution: {exc}")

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
    else:
        top_row = df_result.iloc[0]

        # Détection dynamique des colonnes clés
        country_col = next(
            (c for c in ["country_name", "country", "name"] if c in df_result.columns),
            df_result.columns[0],
        )
        numeric_cols = df_result.select_dtypes(include="number").columns.tolist()
        # On évite d'utiliser 'metric_year' comme score principal si d'autres métriques existent
        score_cols = [c for c in numeric_cols if c != "metric_year"] or numeric_cols

        top_country = top_row[country_col]
        primary_metric = score_cols[0] if score_cols else None

        # Carte KPI mise en avant pour le #1 match
        with st.container(border=True):
            st.caption("🏆 MEILLEUR MATCH SELON VOS CRITÈRES")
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
                st.metric(label="Rang", value="#1")
                if "metric_year" in df_result.columns and pd.notna(top_row["metric_year"]):
                    st.caption(f"Année : {int(top_row['metric_year'])}")

        st.divider()

        # Tableau complet + graphique
        tab_res, tab_sql = st.tabs(["📊 Classement complet & Graphique", "💻 Requête SQL"])

        with tab_res:
            st.dataframe(df_result, use_container_width=True, hide_index=True)

            if score_cols:
                selected_metric = st.selectbox(
                    "Comparer les pays sur la métrique :",
                    score_cols,
                    key="bar_metric_select",
                    format_func=lambda col: col.replace("_", " ").title(),
                )
                chart_df = df_result.set_index(country_col)[selected_metric]
                st.bar_chart(chart_df)

            # Choix automatique de la colonne géographique pour Plotly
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
                    "Métrique affichée sur la carte :",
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
                st.plotly_chart(fig_map, use_container_width=True)
            else:
                st.info("Ajoute une colonne pays (`country_code` ou `country_name`) et une métrique numérique pour afficher la carte.")

        with tab_sql:
            st.code(sql_query, language="sql")

            total_ms = total_s * 1000
            m1, m2, m3 = st.columns(3)
            m1.metric("LLM SQL Generation", f"{llm_ms / 1000:.2f} s" if llm_ms >= 1000 else f"{llm_ms:.0f} ms")
            m2.metric("DuckDB Execution", f"{db_ms:.0f} ms")
            m3.metric("Total Response Time", f"{total_ms / 1000:.2f} s" if total_ms >= 1000 else f"{total_ms:.0f} ms")