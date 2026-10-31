from pathlib import Path
import duckdb
import pandas as pd
import openpyxl

# Configuration des chemins
DB_FILE = "country_analytics.duckdb"
BASE_DIR = Path(__file__).resolve().parent.parent
EXCEL_PATH = BASE_DIR / "data" / "raw" / "wri_indicators.xlsx"


def ingest_all_wri_data():
    print(f"⏳ Lecture du fichier Excel complet : '{EXCEL_PATH}'...")

    if not EXCEL_PATH.exists():
        print(f"❌ Fichier introuvable : {EXCEL_PATH}")
        return

    db_path = BASE_DIR / DB_FILE
    conn = duckdb.connect(str(db_path))

    # 1. Chargement de TOUT l'onglet baseline
    print("📊 Ingestion intégrale de 'country_baseline'...")
    df_baseline = pd.read_excel(EXCEL_PATH, sheet_name="country_baseline")
    conn.execute(
        "CREATE OR REPLACE TABLE raw_wri_country_baseline AS SELECT * FROM df_baseline"
    )
    print(
        f"✅ Table 'raw_wri_country_baseline' créée ({len(df_baseline)} lignes)."
    )

    # 2. Chargement de TOUT l'onglet future
    print("🔮 Ingestion intégrale de 'country_future'...")
    df_future = pd.read_excel(EXCEL_PATH, sheet_name="country_future")
    conn.execute(
        "CREATE OR REPLACE TABLE raw_wri_country_future AS SELECT * FROM df_future"
    )
    print(
        f"✅ Table 'raw_wri_country_future' créée ({len(df_future)} lignes)."
    )

    conn.close()
    print("🎉 Ingestion complète terminée dans DuckDB !")


if __name__ == "__main__":
    ingest_all_wri_data()