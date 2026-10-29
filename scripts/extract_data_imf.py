from pathlib import Path
import duckdb
import pandas as pd

DB_FILE = "country_analytics.duckdb"

# Définition dynamique de la racine du projet (un dossier au-dessus du dossier 'scripts')
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_CSV_PATH = BASE_DIR / "data" / "raw" / "imf_indicators.csv"


def load_imf_raw_to_duckdb() -> None:
  """Lit le fichier brut local FMI depuis data/raw/imf_indicators.csv

  et charge la table 'raw_imf_metrics' dans DuckDB.
  """
  print(f"⏳ Lecture du fichier brut : '{RAW_CSV_PATH}'...")

  if not RAW_CSV_PATH.exists():
    print(f"❌ Fichier introuvable à l'emplacement : {RAW_CSV_PATH}")
    return

  try:
    df = pd.read_csv(RAW_CSV_PATH, low_memory=False)

    if df.empty:
      print("⚠ Le fichier CSV est vide.")
      return

    # Connexion à la base DuckDB située à la racine du projet
    db_path = BASE_DIR / DB_FILE
    print(f"💾 Connexion à DuckDB ('{db_path}')...")
    conn = duckdb.connect(str(db_path))

    # Ingestion dans la table brute raw_imf_metrics
    conn.execute("CREATE OR REPLACE TABLE raw_imf_metrics AS SELECT * FROM df")

    print(
        f"🎉 Table 'raw_imf_metrics' créée avec succès ({len(df)} lignes) !"
    )

    print("\n--- APERÇU : raw_imf_metrics ---")
    print(conn.execute("SELECT * FROM raw_imf_metrics LIMIT 5").df())

    conn.close()

  except Exception as e:
    print(f"❌ Erreur lors du chargement dans DuckDB : {e}")


if __name__ == "__main__":
  load_imf_raw_to_duckdb()