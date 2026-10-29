import wbgapi as wb

# Test direct pour voir si l'indicateur retourne des données pour la France
print("Début du test...")
print(wb.data.get("GC.BAL.CASH.GD.ZS", "FRA", mrv=5))
print("Test termine.")