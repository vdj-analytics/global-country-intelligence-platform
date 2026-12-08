# Contain the logic for connecting to DuckDB, constructing the system prompt
# (incorporating the contents of your manifest.json or your tables),
# and calling the LLM to transform the user's sentence into a SQL query.
import json
import os
from pathlib import Path

import duckdb
import streamlit as st
from google import genai
from openai import OpenAI


class LLMProvider:
    """Abstract base class to unify different LLM providers for Text-to-SQL tasks."""

    def generate_sql(self, prompt: str, schema_context: str) -> str:
        raise NotImplementedError


class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str, model_name: str = "gemini-4-hydrogen"):
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name

    def generate_sql(self, prompt: str, schema_context: str) -> str:
        system_prompt = f"""
        You are an expert Text-to-SQL agent for DuckDB.
        Based on the database schema and dbt documentation below, translate the user's request into a valid DuckDB SQL query.
        Return ONLY the raw SQL code, without markdown formatting (no ```sql) or explanations.

        Database Schema & Semantic Rules:
        {schema_context}
        """
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=f"{system_prompt}\n\nUser request: {prompt}",
        )
        return (response.text or "").replace("```sql", "").replace("```", "").strip()


class OpenAICompatibleProvider(LLMProvider):
    def __init__(self, api_key: str, base_url: str, model_name: str):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model_name = model_name

    def generate_sql(self, prompt: str, schema_context: str) -> str:
        system_prompt = (
            "You are an expert Text-to-SQL agent for DuckDB. "
            "Translate the user request into a valid DuckDB SQL query. "
            "Return ONLY the raw SQL query, without markdown blocks or explanations.\n\n"
            f"Database Schema & Semantic Rules:\n{schema_context}"
        )
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
        )
        content = response.choices[0].message.content or ""
        return content.replace("```sql", "").replace("```", "").strip()


# --- Utility Functions ---

def get_db_connection(db_path: str | Path):
    """Establish a read-only connection to the DuckDB database."""
    resolved_db_path = Path(db_path)
    if not resolved_db_path.exists():
        raise FileNotFoundError(f"DuckDB database not found at: {resolved_db_path}")
    # Disable external access so LLM-generated SQL cannot read server files
    # (e.g. secrets.toml or /proc/self/environ, which exposes the API keys)
    return duckdb.connect(
        str(resolved_db_path),
        read_only=True,
        config={"enable_external_access": False},
    )

def get_schema_description(manifest_path: str | Path) -> str:
    """
    Parses the dbt manifest.json to dynamically inject table and column documentation into the LLM prompt.
    """
    target_models = ["dim_countries", "fct_global_metrics", "dim_dates"]
    schema_lines = []
    resolved_manifest_path = Path(manifest_path)

    if resolved_manifest_path.is_file():
        with open(resolved_manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        nodes = manifest.get("nodes", {})
        for _, node_data in nodes.items():
            if node_data.get("resource_type") == "model" and node_data.get("name") in target_models:
                table_schema = node_data.get("schema", "main_marts")
                table_name = node_data["name"]
                table_desc = node_data.get("description", "")
                schema_lines.append(f"Table: {table_schema}.{table_name} — {table_desc}")

                columns = node_data.get("columns", {})
                for col_name, col_info in columns.items():
                    col_desc = col_info.get("description", "No description")
                    schema_lines.append(f"  - {col_name}: {col_desc}")
                schema_lines.append("")
    else:
        schema_lines.append("""
        - dim_countries (country_code, country_name, region, income_group)
        - fct_global_metrics (country_code, metric_year, data_type, gdp_per_capita_ppp, life_expectancy, societal_safety_security_score, unemployment_rate, water_stress_score, ndgain_score)
        """)

    schema_lines.append("""
    Crucial SQL Generation Rules:
    - Always qualify every table with its schema: main_marts.fct_global_metrics and main_marts.dim_countries.
    - Always join main_marts.fct_global_metrics with main_marts.dim_countries on country_code to display country_name.
    - Valid values for data_type are strictly 'baseline' (historical/past data) and 'projection' (future/forecast data).
    - Filter on data_type = 'baseline' unless the user explicitly asks for forecasts/projections ('FORECAST').
    - By default, for historical/baseline data, filter on the latest available year for the selected metric(s) using a subquery or CTE such as `WHERE year = (SELECT MAX(year) FROM ... WHERE metric_col IS NOT NULL)` (or `data_type = 'baseline'` with the latest available year).
    - Higher is better (ORDER BY ... DESC): gdp_per_capita_ppp, life_expectancy, ndgain_score
    - Lower is better (ORDER BY ... ASC): societal_safety_security_score, unemployment_rate, water_stress_score
    - Always filter out NULL values on the target metric(s) used in ORDER BY or SELECT (e.g., WHERE metric_column IS NOT NULL).
    - Multi-criteria & thematic prompts: When the user asks for a broad concept such as "economic health" or "economy", do NOT rely on a single column (like gdp_per_capita_ppp) alone. Select all relevant economic columns available in the schema (e.g., gdp_per_capita_ppp, unemployment_rate, and any other economic/growth/inflation/income columns present in the mart) and combine them cleanly (e.g., normalized z-score / min-max score or a multi-criteria ORDER BY with proper ASC/DESC directions).
    - Always filter out NULLs (IS NOT NULL) on every column used in scoring, filtering, or ORDER BY.
    - Avoid over-filtering with too many simultaneous IS NOT NULL conditions: when combining multiple indicators into a composite score, do NOT require every secondary column to be non-null in the WHERE clause if that can empty the result set. Require non-null only on core indicator(s) (such as gdp_per_capita_ppp) and the latest year where those indicators exist, compute min-max normalization over non-null values of each metric, and average only the available (non-null) normalized scores for each country.
    """)

    return "\n".join(schema_lines)


def _get_secret(name: str) -> str | None:
    """Read from st.secrets first (Streamlit Cloud or local secrets.toml), then fall back to environment variables."""
    try:
        value = st.secrets.get(name)
    except Exception:  # No secrets.toml found locally
        value = None
    return value or os.getenv(name)


def get_llm_client(provider_name: str) -> LLMProvider:
    """Factory function that instantiates the selected LLM provider."""
    if provider_name == "Google Gemini (Hydrogen)":
        api_key = _get_secret("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("Missing GEMINI_API_KEY (not found in st.secrets or environment).")
        return GeminiProvider(api_key=api_key, model_name="gemini-4-hydrogen")

    if provider_name == "Groq (GPT-OSS 120B)":
        api_key = _get_secret("GROQ_API_KEY")
        if not api_key:
            raise ValueError("Missing GROQ_API_KEY (not found in st.secrets or environment).")
        return OpenAICompatibleProvider(
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
            model_name="openai/gpt-oss-120b",
        )

    raise ValueError(f"Unknown LLM provider: {provider_name}")