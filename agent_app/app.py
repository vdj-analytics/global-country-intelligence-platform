# Manage the user interface using Streamlit (the form, and the display of tables and results).

import streamlit as st
import duckdb
import pandas as pd
from pathlib import Path
from agent_logic import get_db_connection, get_schema_description, get_llm_client
import time
import traceback

DB_PATH = "../country_analytics.duckdb" 

# Streamlit page configuration
st.set_page_config(
    page_title="Expatriation Advisor - AI Agent",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 AI Expatriation Advisor")
st.markdown("Find your ideal country based on multi-criteria data analysis powered by Text-to-SQL.")

# 1. Connexion à DuckDB (mise en cache pour optimiser les performances)
@st.cache_resource
def get_db_connection():
    # Remplace par le chemin réel vers ton fichier .duckdb
    return duckdb.connect(DB_PATH, read_only=True)

con = get_db_connection()


# 3. Barre latérale (Sidebar) pour les choix et les filtres de l'utilisateur
with st.sidebar:
    st.header("⚙️ Configuration & Filters")
    
    # Sélecteur pour comparer les LLM
    selected_provider = st.selectbox(
        "Select LLM Provider:",
        ["Google Gemini (Hydrogen)", "Groq (GPT-OSS 120B)"]
    )
    
    # Zone de texte où l'utilisateur écrit sa recherche en langage naturel
    user_prompt = st.text_area(
        "Describe your relocation project:",
        placeholder="e.g., I'm looking for a safe country in Europe with a strong GDP per capita."
    )
    
    # Bouton pour lancer l'action
    run_btn = st.button("Run Recommendation")

# 4. Zone principale : ce qui se passe quand on clique sur le bouton
if run_btn and user_prompt:
    try:
        # Étape A : Initialisation du LLM choisi dans la liste
        llm = get_llm_client(selected_provider)
        schema_context = get_schema_description()
        
        # Étape B : Demande au LLM de transformer le texte en SQL
        with st.spinner(f"Generating SQL query using {selected_provider}..."):
            t_llm_start = time.perf_counter()
            sql_query = llm.generate_sql(user_prompt, schema_context)
            llm_duration = time.perf_counter() - t_llm_start
            
        # Affichage de la requête SQL générée (très utile pour débugger !)
        st.subheader("💻 Generated SQL Query:")
        st.code(sql_query, language="sql")
        
        # Étape C : Exécution de ce SQL sur DuckDB
        with st.spinner("Executing query on DuckDB..."):
            t_db_start = time.perf_counter()
            df_results = con.execute(sql_query).df()
            db_duration = time.perf_counter() - t_db_start

        total_duration = llm_duration + db_duration

        # Affichage des temps de réponse
        col1, col2, col3 = st.columns(3)
        col1.metric("LLM SQL Generation", f"{llm_duration:.2f} s")
        col2.metric("DuckDB Execution", f"{db_duration * 1000:.0f} ms")
        col3.metric("Total Response Time", f"{total_duration:.2f} s")
            
        # Étape D : Affichage des résultats finaux sous forme de tableau
        st.success(f"Results found: {len(df_results)} countries matching your criteria.")
        st.dataframe(df_results)
        
    except Exception as e:
        st.error(f"An error occurred during execution: {e}")
        st.code(traceback.format_exc())

elif run_btn:
    st.warning("Please enter a description for your relocation project in the sidebar.")