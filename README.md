# 🌍 Global Country Intelligence Platform

An end-to-end analytics project that compares countries on economy, public finance, health, governance, security and climate indicators. Public data from five international sources is extracted with Python, modelled with **dbt** on **DuckDB**, explored in a **Power BI** dashboard, and queried in plain English through an **AI Text-to-SQL agent** built with **Streamlit**.

> Question the project answers: *which country fits best, on which criteria, and how is it trending?*

**🚀 Live demo:** [AI Expatriation Advisor on Streamlit Cloud](https://gcip-ai-agent.streamlit.app/) (password-protected, access on request)

![Power BI dashboard – Country comparison page: GDP per capita (PPP) ranking of countries for 2024](docs/Power-BI-report/screenshot_power-bi_page_1.png)

---

## Table of contents

- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Data sources](#data-sources)
- [Data model (dbt)](#data-model-dbt)
- [Power BI dashboard](#power-bi-dashboard)
- [AI agent (Text-to-SQL)](#ai-agent-text-to-sql)
- [Available indicators](#available-indicators)
- [Getting started](#getting-started)
- [Repository structure](#repository-structure)
- [Limitations](#limitations)

---

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        WB[World Bank API]
        IMF[IMF WEO]
        ND[ND-GAIN]
        QOG[QoG / Global Peace Index]
        WRI[WRI Aqueduct]
    end

    subgraph Ingestion["Python ingestion (scripts/)"]
        PY[extract_data_*.py]
    end

    subgraph Warehouse["DuckDB · country_analytics.duckdb"]
        RAW[(raw_* tables)]
        STG[staging views]
        INT[intermediate views]
        MART[(marts tables<br/>fct_global_metrics<br/>dim_countries · dim_dates)]
    end

    subgraph Consumption
        PBI[Power BI dashboard]
        APP[Streamlit AI agent<br/>Text-to-SQL]
    end

    WB & IMF & ND & QOG & WRI --> PY --> RAW
    RAW -->|dbt| STG -->|dbt| INT -->|dbt| MART
    MART --> PBI
    MART --> APP
    LLM[Groq · Gemini] <--> APP
```

1. **Ingestion**: Python scripts pull each source (API, ZIP download or raw files in `data/raw/`) and load it as `raw_*` tables into a single DuckDB file.
2. **Transformation**: dbt cleans, standardises and pivots the data into a star schema (`main_marts`).
3. **Consumption**: the Power BI report and the Streamlit agent both read the same marts, so every number comes from one source of truth.

---

## Tech stack

| Layer | Tools |
| --- | --- |
| Language | Python 3 |
| Ingestion | `pandas`, `wbgapi` (World Bank API), `requests`, `openpyxl` |
| Storage / warehouse | DuckDB (single local file `country_analytics.duckdb`) |
| Transformation | dbt Core + `dbt-duckdb` (staging → intermediate → marts, tests, docs) |
| BI | Power BI Desktop, saved as a PBIP project (TMDL semantic model + PBIR report, Git-friendly) |
| AI app | Streamlit, Plotly, `openai` SDK (Groq endpoint), `google-genai` (Gemini) |
| LLMs | Groq `openai/gpt-oss-120b`, Google Gemini |

---

## Data sources

| Source | What it provides | How it is loaded |
| --- | --- | --- |
| [World Bank – WDI & WGI](https://data.worldbank.org/) | GDP per capita (PPP), life expectancy, control of corruption, demography | API via `wbgapi` (`scripts/extract_data_wb.py`) |
| [IMF – World Economic Outlook](https://www.imf.org/en/Publications/WEO) | Real GDP growth, unemployment, government debt, budget balance, revenue | Raw CSV `data/raw/imf_indicators.csv` (`scripts/extract_data_imf.py`) |
| [ND-GAIN (University of Notre Dame)](https://gain.nd.edu/) | Climate adaptation index and readiness | Official ZIP archive (`scripts/extract_data_ndgain.py`) |
| [QoG – Quality of Government dataset](https://www.gu.se/en/quality-government) | Global Peace Index "Societal safety & security" | Raw CSV `data/raw/qog_indicators.csv` (`scripts/extract_data_qog.py`) |
| [WRI Aqueduct](https://www.wri.org/aqueduct) | Baseline water stress and 2030 / 2050 / 2080 projections | Raw Excel `data/raw/wri_indicators.xlsx` (`scripts/extract_data_wri.py`) |

---

## Data model (dbt)

The dbt project lives in [`global_country_intelligence_dbt/`](global_country_intelligence_dbt/) and follows a three-layer approach:

| Layer | Schema | Materialisation | Role |
| --- | --- | --- | --- |
| `staging` | `main_staging` | view | One model per source (`stg_worldbank_metrics`, `stg_imf_metrics`, `stg_ndgain_metrics`, `stg_qog_metrics`, `stg_wri_metrics`, `stg_countries`): renaming, typing, cleaning |
| `intermediate` | `main_intermediate` | view | `int_global_metrics` unions every source into one long table (country × year × indicator), rescales percentages and maps IMF country codes to ISO-3; `int_countries` adds World Bank region names |
| `marts` | `main_marts` | table | Star schema used by Power BI and the agent |

**Marts**

- `fct_global_metrics` — one row per **country × year × data type** (`baseline` = observed, `projection` = forecast), one column per indicator.
- `dim_countries` — ISO-3 code, country name, capital, region, coordinates.
- `dim_dates` — calendar years 2000–2080, with current-year and past/current flags.

Seeds: `seed_country_mapping.csv` maps IMF country codes to ISO-3, `seed_indicators.csv` documents indicator metadata. Column-level documentation and tests are in the `_*_models.yml` files.

---

## Power BI dashboard

The report is in [`power-bi/gcip_c1/`](power-bi/gcip_c1/) and is stored in **PBIP format**, so the semantic model (TMDL) and the report (PBIR) are versioned as plain text. It has four pages sharing one visual design (filter panel on the left, KPI tiles, rounded cards):

| Page | Question it answers | Main visuals |
| --- | --- | --- |
| **Country comparison** | How do selected countries compare on one indicator, for one year? | Year / indicator / region / country filters, KPI tiles (unit, reading direction, leader), ranked bar chart, detail table with dynamic rank |
| **Country evolution** | How has one country evolved over time? | Observed values (solid line) vs projections (dotted line), thematic score over time, score and 5-year change cards |
| **Best countries** | Who leads the world, overall and by theme? | Best country overall and per theme, global ranking, top 10 for the selected theme, thematic ranking with data coverage |
| **Country vs country** | How do two (or more) countries compare across every theme and indicator? | Global score and world rank per country, score by theme, matrix of the 12 indicators with the leading country highlighted |

<table>
  <tr>
    <td width="50%"><a href="docs/Power-BI-report/screenshot_power-bi_page_1.png"><img src="docs/Power-BI-report/screenshot_power-bi_page_1.png" alt="Country comparison page: countries ranked by GDP per capita (PPP) with KPI tiles and a detail table"></a><br><sub><b>Country comparison</b></sub></td>
    <td width="50%"><a href="docs/Power-BI-report/screenshot_power-bi_page_2.png"><img src="docs/Power-BI-report/screenshot_power-bi_page_2.png" alt="Country evolution page: observed and projected values over time and thematic score trend for one country"></a><br><sub><b>Country evolution</b></sub></td>
  </tr>
  <tr>
    <td width="50%"><a href="docs/Power-BI-report/screenshot_power-bi_page_3.png"><img src="docs/Power-BI-report/screenshot_power-bi_page_3.png" alt="Best countries page: best country overall and by theme, global ranking and top 10 for the selected theme"></a><br><sub><b>Best countries</b></sub></td>
    <td width="50%"><a href="docs/Power-BI-report/screenshot_power-bi_page_4.png"><img src="docs/Power-BI-report/screenshot_power-bi_page_4.png" alt="Country vs country page: France, Italy, Spain and Sweden compared by global score, score by theme and indicator matrix"></a><br><sub><b>Country vs country</b></sub></td>
  </tr>
</table>

**Key modelling choices**

- An `Indicator` **field parameter** lets users switch the indicator shown in visuals; it also carries each indicator's theme, unit and reading direction ("Higher is better" / "Lower is better").
- **Dynamic ranks** rank countries among the current selection and respect each indicator's reading direction.
- A **thematic score (0–100)** normalises each indicator between the worst (0) and best (100) country of the year, then averages the indicators of a theme. The **global score** averages the four themes, each weighing the same.
- **World ranks** and "best country" only include countries with **at least 50 % of the indicators** available, so a territory with a single data point cannot top the ranking.

---

## AI agent (Text-to-SQL)

[`agent_app/`](agent_app/) is a Streamlit app, *AI Expatriation Advisor*, that turns a plain-English question into a DuckDB SQL query and answers it from the marts.

👉 **Try it online:** [gcip-ai-agent.streamlit.app](https://gcip-ai-agent.streamlit.app/) — deployed on Streamlit Community Cloud, password-protected (access on request).

![AI agent demo: a plain-English question is turned into a SQL query, then answered with a ranking table, a chart and a world map](docs/AI-agent/agent-IA_text-to-sql.gif)

<details>
<summary>Home screen of the app</summary>

![AI Expatriation Advisor home screen: LLM provider selector, quick prompts and relocation project input](docs/AI-agent/screenshot_streamlit-app.png)

</details>

**How it works**

1. The user describes what they are looking for (e.g. *"Top 10 safest countries in the world"*) or picks a quick prompt (Economic health, Employment & GDP, Safety, Governance, Environment, Health).
2. The app builds the prompt context from the **dbt `manifest.json`**: table and column descriptions of `fct_global_metrics`, `dim_countries` and `dim_dates`, plus business rules (always join on `country_code`, use `baseline` data by default, use the latest available year, filter out NULLs, sort in each indicator's reading direction, build a normalised composite score for broad themes).
3. The selected LLM (**Groq GPT-OSS 120B** or **Google Gemini**) returns a SQL query.
4. The query runs on DuckDB and the app shows:
   - the best match (country, region, main metric, year);
   - the full ranking table and a bar chart;
   - a choropleth world map;
   - the generated SQL with LLM and DuckDB response times.

**Safeguards**

- Password-protected access (`APP_PASSWORD`, constant-time comparison).
- DuckDB opened **read-only** with **external access disabled**, so generated SQL cannot write data or read server files such as the secrets.
- API keys are read from Streamlit secrets or environment variables and never committed (`agent_app/.streamlit/` is git-ignored).

---

## Available indicators

All indicators are columns of `main_marts.fct_global_metrics` and can be queried by the agent. The first 12 are the ones scored and ranked in the Power BI report.

| Theme | Indicator | Column | Unit | Reading | Source |
| --- | --- | --- | --- | --- | --- |
| Economics & Public Finance | GDP per capita (PPP) | `gdp_per_capita_ppp` | Current international $ (PPP) | Higher is better | World Bank |
| Economics & Public Finance | Real GDP growth rate | `real_gdp_growth_rate` | % per year | Higher is better | IMF |
| Economics & Public Finance | Unemployment rate | `unemployment_rate` | % of labour force | Lower is better | IMF |
| Economics & Public Finance | Government debt | `govt_debt_pct_gdp` | % of GDP | Lower is better | IMF |
| Economics & Public Finance | Government budget balance | `govt_budget_balance_pct_gdp` | % of GDP | Higher is better | IMF |
| Economics & Public Finance | Fiscal pressure (government revenue) | `fiscal_pressure_pct_gdp` | % of GDP | Lower is better | IMF |
| Health & Well-being | Life expectancy at birth | `life_expectancy` | Years | Higher is better | World Bank |
| Governance & Security | Control of corruption | `control_corruption_index` | 0–100 scale | Higher is better | World Bank (WGI) |
| Governance & Security | Societal safety & security | `societal_safety_security_score` | Score 1–5 | Lower is better | Global Peace Index (via QoG) |
| Environment & Climate | ND-GAIN index | `ndgain_score` | Score 0–100 | Higher is better | ND-GAIN |
| Environment & Climate | ND-GAIN readiness | `ndgain_readiness` | Score 0–1 | Higher is better | ND-GAIN |
| Environment & Climate | Baseline water stress | `water_stress_score` | Score 0–5 | Lower is better | WRI Aqueduct |
| Demography | Total population | `total_population` | People | — | World Bank |
| Demography | Population density | `population_density` | People per km² | — | World Bank |
| Demography | Fertility rate | `fertility_rate` | Births per woman | — | World Bank |
| Demography | Net migration | `net_migration` | People | — | World Bank |
| Demography | Population aged 0–14 / 15–64 / 65+ | `population_ages_*_pct` | % of population | — | World Bank |
| Economics & Public Finance | PPP conversion factor | `ppp_conversion_factor` | Local currency per international $ | — | World Bank |

**Coverage**: most series run from 2010 (World Bank, ND-GAIN) or 2000 (IMF) to the latest release. IMF series include **WEO forecasts up to 2031**, ND-GAIN stops in 2019, and water stress has one observed year (2023) plus projections for 2030, 2050 and 2080.

---

## Getting started

### Prerequisites

- Python 3.11+
- Power BI Desktop (to open the report)
- API keys for [Groq](https://console.groq.com/) and/or [Google AI Studio](https://aistudio.google.com/) (for the agent)

### 1. Install

```bash
git clone https://github.com/vdj-analytics/global-country-intelligence-platform.git
cd global-country-intelligence-platform
python -m venv .venv
# Windows: .venv\Scripts\activate   ·   macOS/Linux: source .venv/bin/activate
pip install dbt-duckdb wbgapi requests openpyxl
pip install -r agent_app/requirements.txt
```

### 2. Load the raw data

Run from the repository root (each script writes `raw_*` tables into `country_analytics.duckdb`):

```bash
python scripts/extract_data_wb.py
python scripts/extract_data_ndgain.py
python scripts/extract_data_imf.py
python scripts/extract_data_qog.py
python scripts/extract_data_wri.py
```

### 3. Build the models with dbt

Add a profile in `~/.dbt/profiles.yml`:

```yaml
global_country_intelligence_dbt:
  target: dev
  outputs:
    dev:
      type: duckdb
      path: "../country_analytics.duckdb"
      threads: 1
```

Then:

```bash
cd global_country_intelligence_dbt
dbt seed
dbt build           # runs the models and their tests
dbt docs generate   # also produces target/manifest.json, used by the agent
```

### 4. Open the dashboard

Open `power-bi/gcip_c1/gci_dashboard.pbip` in Power BI Desktop and refresh the data.

### 5. Run the AI agent

Create `agent_app/.streamlit/secrets.toml` (never commit it):

```toml
APP_PASSWORD = "choose-a-password"
GROQ_API_KEY = "your-groq-key"
GEMINI_API_KEY = "your-gemini-key"
```

Then:

```bash
cd agent_app
streamlit run app.py
```

---

## Repository structure

```text
global-country-intelligence-platform/
├── docs/                         # README media: Power BI report screenshots, AI agent GIF and screenshot
├── scripts/                      # Python ingestion scripts (one per source)
├── data/raw/                     # Raw source files (IMF, QoG, WRI)
├── global_country_intelligence_dbt/
│   ├── models/
│   │   ├── staging/              # One model per source
│   │   ├── intermediate/         # Unioned long table + country regions
│   │   └── marts/                # fct_global_metrics, dim_countries, dim_dates
│   └── seeds/                    # Country code mapping, indicator metadata
├── power-bi/gcip_c1/             # Power BI project (PBIP: TMDL model + PBIR report)
├── agent_app/                    # Streamlit Text-to-SQL agent
│   ├── app.py                    # User interface
│   ├── agent_logic.py            # Schema context, LLM providers, DuckDB connection
│   └── auth.py                   # Password gate
└── country_analytics.duckdb      # DuckDB database (raw + marts)
```

---

## Limitations

- **Data coverage varies by year and country**: scores and rankings are computed on the indicators available, so a sudden change can reflect an indicator appearing or disappearing.
- **IMF forecasts** (2027–2031) are stored as `baseline` rows and are therefore treated as observed values.
- **Small territories** (Macao, Monaco, Liechtenstein…) can rank high because of min–max normalisation and missing data; the 50 % coverage rule limits but does not remove this effect.
- **The agent's answers depend on the LLM**: always check the generated SQL shown in the app.
- `target/` is git-ignored, so `manifest.json` must be generated locally (`dbt docs generate`); without it the agent falls back to a shorter built-in schema description.
