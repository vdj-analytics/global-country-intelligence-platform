import io
import os
import zipfile
import duckdb
import pandas as pd
import requests

# Configuration
DB_FILE = "country_analytics.duckdb"
YEAR_START = 2010
LOCAL_ZIP_PATH = "resources.zip"

# Archive ZIP officielle ND-GAIN
NDGAIN_ZIP_URL = "https://gain.nd.edu/assets/437409/resources.zip"

INDICATORS_MAP = {
    "gain": ("ndgain_overall_index", "Index global ND-GAIN"),
    "vulnerability": (
        "climate_vulnerability",
        "Score de vulnérabilité climatique",
    ),
    "readiness": (
        "climate_readiness",
        "Score de préparation et résilience",
    ),
}


def get_ndgain_zip_bytes() -> bytes:
    """Récupère les octets du fichier ZIP ND-GAIN (local ou via téléchargement avec User-Agent)."""
    # 1. Vérification si le fichier a été téléchargé manuellement à la racine
    if os.path.exists(LOCAL_ZIP_PATH):
        print(f"📁 Fichier local trouvé : '{LOCAL_ZIP_PATH}'. Traitement en cours...")
        with open(LOCAL_ZIP_PATH, "rb") as f:
            return f.read()

    # 2. Sinon, tentative de téléchargement avec un User-Agent de navigateur
    print("📥 Téléchargement des données ND-GAIN (Global Adaptation Initiative)...")
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    try:
        response = requests.get(NDGAIN_ZIP_URL, headers=headers, timeout=30)
        response.raise_for_status()
        return response.content
    except Exception as e:
        print(f"❌ Erreur lors du téléchargement direct : {e}")
        print("\n💡 ASTUCE : Vous pouvez télécharger le fichier ZIP depuis votre navigateur :")
        print("   https://gain.nd.edu/our-work/country-index/download-data/")
        print(f"   puis placez-le à la racine de votre projet sous le nom '{LOCAL_ZIP_PATH}'.")
        raise e


def download_and_extract_ndgain() -> pd.DataFrame:
    """Télécharge, extrait et dépivote les fichiers CSV ND-GAIN."""
    zip_bytes = get_ndgain_zip_bytes()
    z = zipfile.ZipFile(io.BytesIO(zip_bytes))

    all_dfs = []

    for file_key, (alias, desc) in INDICATORS_MAP.items():
        matching_files = [
            f for f in z.namelist() if f.endswith(f"{file_key}.csv")
        ]

        if not matching_files:
            continue

        target_file = matching_files[0]
        print(f"📄 Traitement du fichier : {target_file}")

        with z.open(target_file) as f:
            df = pd.read_csv(f)

        id_cols = [c for c in ["ISO3", "Name"] if c in df.columns]
        year_cols = [c for c in df.columns if c.isdigit()]

        df_long = df.melt(
            id_vars=id_cols,
            value_vars=year_cols,
            var_name="year",
            value_name="value",
        )

        df_long["year"] = df_long["year"].astype(int)
        df_long = df_long[df_long["year"] >= YEAR_START]

        df_long = df_long.rename(columns={"ISO3": "country_iso3"})
        df_long["indicator_code"] = f"ndgain_{file_key}"
        df_long["indicator_alias"] = alias

        cols = [
            "country_iso3",
            "indicator_code",
            "indicator_alias",
            "year",
            "value",
        ]
        all_dfs.append(df_long[cols])

    df_ndgain = pd.concat(all_dfs, ignore_index=True)
    df_ndgain["value"] = pd.to_numeric(df_ndgain["value"], errors="coerce")
    df_ndgain = df_ndgain.dropna(subset=["country_iso3", "value"])

    print(f"✅ {len(df_ndgain)} lignes d'indicateurs ND-GAIN extraites.")
    return df_ndgain


def save_to_duckdb(df_ndgain: pd.DataFrame):
    """Stocke les données dans la table 'raw_ndgain_metrics' de DuckDB."""
    print(f"💾 Connexion à DuckDB ('{DB_FILE}')...")
    conn = duckdb.connect(DB_FILE)

    conn.execute(
        "DROP TABLE IF EXISTS raw_ndgain_metrics"
    )

    conn.execute(
        "CREATE TABLE IF NOT EXISTS raw_ndgain_metrics AS SELECT * FROM df_ndgain"
    )

    print("🎉 Ingestion ND-GAIN terminée avec succès !")

    print("\n--- APERÇU : raw_ndgain_metrics ---")
    print(conn.execute("SELECT * FROM raw_ndgain_metrics LIMIT 5").df())

    conn.close()


if __name__ == "__main__":
    df_ndgain = download_and_extract_ndgain()
    save_to_duckdb(df_ndgain)