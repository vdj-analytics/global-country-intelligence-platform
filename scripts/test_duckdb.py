import duckdb
import pandas as pd
from pathlib import Path

# Remplace par le chemin exact vers ton fichier .duckdb généré par dbt
#DB_PATH = "chemin/vers/ton/projet/duckdb/target/countries.duckdb"

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "country_analytics.duckdb" 

def test_connection():
    # Connexion à DuckDB en lecture seule (recommandé pour l'application)
    con = duckdb.connect(DB_PATH, read_only=True)
    
    # Test d'une requête simple sur ta table de faits
    query = "SELECT country_code, metric_year, gdp_per_capita_ppp FROM main_marts.fct_global_metrics LIMIT 5"
    df = con.execute(query).df()
    
    print("Connexion réussie ! Voici un extrait de ta base :")
    print(df)
    
    con.close()

if __name__ == "__main__":
    test_connection()