import duckdb
import datetime
import pandas as pd
import wbgapi as wb

# ------------------------------------------------------------------------------
# CONFIGURATION ET DÉFINITION DES INDICATEURS BANQUE MONDIALE
# ------------------------------------------------------------------------------
DB_FILE = "country_analytics.duckdb"
YEAR_START = 2010
YEAR_END = datetime.datetime.now().year

# Mapping : Code Banque Mondiale -> Nom métier / Code interne
INDICATORS = {
    # 1. Économie & Finances publiques
    "NY.GDP.PCAP.PP.CD": "gdp_per_capita_ppp", # gdp_per_capita_ppp
    "GC.DOD.TOTL.GD.ZS": "central_govt_debt_gdp",
    "GC.BAL.CASH.GD.ZS": "cash_surplus_deficit_gdp",
    "PA.NUS.PPP": "ppp_conversion_factor", # ppp_conversion_factor
    "IC.TAX.TOTL.CP.ZS": "total_tax_rate",
    # 2. Démographie
    "EN.POP.DNST": "population_density", # population_density
    "SP.DYN.TFRT.IN": "fertility_rate", # fertility_rate
    "SM.POP.NETM": "net_migration", # net_migration
    "SP.POP.TOTL": "total_population", # total population
    "SP.POP.0014.TO.ZS": "population_ages_0_14_pct", # population percentage 0-14
    "SP.POP.1564.TO.ZS": "population_ages_15_64_pct", # population percentage 15-64
    "SP.POP.65UP.TO.ZS": "population_ages_65_up_pct", # population percentage 65-above
    # 3. Environnement
    "EN.ATM.PM25.MC.M1": "pm25_air_pollution",
    # 4. Gouvernance & Corruption 
    "GOV_WGI_CC_SC": "control_corruption_score", # corruption index
    # 5. Qualité de vie
    "SP.DYN.LE00.IN": "life_expectancy",  # life expectancy at birth

}


def extract_country_metadata() -> pd.DataFrame:
    """Récupère la liste des pays officiels avec leurs métadonnées

    Exclut les agrégats régionaux/mondiaux (ex: 'World', 'Euro Area').
    """
    print("🌍 Extractions des métadonnées des pays...")

    # Utilisation de .DataFrame() au lieu de .df()
    df_countries = wb.economy.DataFrame().reset_index()

    # Filtre : On garde uniquement les vrais pays
    if "aggregate" in df_countries.columns:
        df_countries = df_countries[df_countries["aggregate"] == False]

    df_countries = df_countries[
        (df_countries["region"].notna()) & (df_countries["region"] != "")
    ]

    # Renommage des colonnes
    df_countries = df_countries.rename(
        columns={
            "id": "country_iso3",
            "name": "country_name",
            "region": "region_code",
            "incomeLevel": "income_level_code",
            "capitalCity": "capital_city",
            "longitude": "longitude",
            "latitude": "latitude",
        }
    )

    cols = [
        "country_iso3",
        "country_name",
        "region_code",
        "income_level_code",
        "capital_city",
        "longitude",
        "latitude",
    ]
    # Sélection des colonnes présentes
    existing_cols = [c for c in cols if c in df_countries.columns]

    return df_countries[existing_cols]


def extract_worldbank_metrics(valid_countries: list) -> pd.DataFrame:
    """Extrait l'ensemble des indicateurs Banque Mondiale définis dans INDICATORS"""
    print("📊 Extraction des indicateurs Banque Mondiale (2010 - 2024)...")

    records = []
    indicator_codes = list(INDICATORS.keys())

    # Extraction via l'API wbgapi
    for row in wb.data.fetch(
        indicator_codes,
        economy=valid_countries,
        time=range(YEAR_START, YEAR_END + 1),
    ):
        raw_year = row["time"]
        year = (
            int(raw_year.replace("YR", ""))
            if isinstance(raw_year, str)
            else int(raw_year)
        )

        records.append(
            {
                "country_iso3": row["economy"],
                "indicator_code": row["series"],
                "indicator_alias": INDICATORS.get(row["series"], row["series"]),
                "year": year,
                "value": row["value"],
            }
        )

    df_metrics = pd.DataFrame(records)
    print(f"✅ {len(df_metrics)} lignes d'indicateurs récupérées.")
    return df_metrics


def save_to_duckdb(df_countries: pd.DataFrame, df_metrics: pd.DataFrame):
    """Insère les DataFrames dans les tables 'raw' de DuckDB"""
    print(f"💾 Connexion à la base DuckDB : '{DB_FILE}'...")
    conn = duckdb.connect(DB_FILE)

    # 1. Suppresion des tables actuelles
    conn.execute(
        "DROP TABLE IF EXISTS raw_countries"
    )

    conn.execute(
        "DROP TABLE IF EXISTS raw_worldbank_metrics"
    )

    # 2. Sauvegarde de la table brute des pays
    conn.execute(
        "CREATE TABLE IF NOT EXISTS raw_countries AS SELECT * FROM df_countries"
    )

    # 3. Sauvegarde de la table brute des métriques Banque Mondiale
    conn.execute(
        "CREATE TABLE IF NOT EXISTS raw_worldbank_metrics AS SELECT * FROM df_metrics"
    )

    print("🎉 Ingestion terminée avec succès dans DuckDB !")

    # Affichage d'un aperçu
    print("\n--- APERÇU : raw_countries ---")
    print(conn.execute("SELECT * FROM raw_countries LIMIT 5").df())

    print("\n--- APERÇU : raw_worldbank_metrics ---")
    print(conn.execute("SELECT * FROM raw_worldbank_metrics LIMIT 5").df())

    conn.close()


if __name__ == "__main__":
    # Executer le pipeline d'ingestion
    df_countries = extract_country_metadata()
    valid_country_codes = df_countries["country_iso3"].tolist()
    df_metrics = extract_worldbank_metrics(valid_country_codes)
    save_to_duckdb(df_countries, df_metrics)