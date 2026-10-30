import wbgapi as wb
import pandas as pd

def test_corruption_indicator():
    indicator = "CC.EST"
    print(f"🔍 Test de récupération pour l'indicateur : {indicator}")
    
    try:
        # 1. Vérification des métadonnées de la série
        info = wb.series.get(indicator)
        print(f"✅ Série trouvée : {info.get('name', 'Nom non disponible')}")
    except Exception as e:
        print(f"⚠️ Erreur sur les métadonnées de la série : {e}")

    try:
        # 2. Test de récupération des données pour un pays test (ex: France 'FRA') sur les dernières années
        df = wb.data.DataFrame(indicator, 'FRA', time=range(2018, 2024), numericTimeKeys=True)
        print("✅ Données récupérées avec succès pour la France :")
        print(df)
    except Exception as e:
        print(f"❌ Erreur lors de la récupération des données pour {indicator} : {e}")

if __name__ == "__main__":
    test_corruption_indicator()