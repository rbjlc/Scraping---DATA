import json

with open("sample_panty.json") as f:
    p = json.load(f)

nom = p["title"]
print("Nom:", nom)

categorie = "Autre"
nom_lower = nom.lower()
if "tanga" in nom_lower: categorie = "Tanga"
elif "culotte" in nom_lower: categorie = "Culotte"
elif "boxer" in nom_lower: categorie = "Boxer"
elif "shorty" in nom_lower: categorie = "Shorty"
elif "maillot" in nom_lower: categorie = "Maillot"

print("Categorie:", categorie)

options = p.get("options", [])
taille_opt = None
flux_opt = None
couleur_opt = None

for opt in options:
    name = opt["name"].lower()
    position = f"option{opt['position']}"
    if "taille" in name or "size" in name:
        taille_opt = position
    elif "absorption" in name or "flux" in name:
        flux_opt = position
    elif "couleur" in name or "color" in name:
        couleur_opt = position

tailles = set()
fluxes = set()
couleurs = set()
prix_list = []

for v in p.get("variants", []):
    if taille_opt and v.get(taille_opt): tailles.add(v[taille_opt])
    if flux_opt and v.get(flux_opt): fluxes.add(v[flux_opt])
    if couleur_opt and v.get(couleur_opt): couleurs.add(v[couleur_opt])
    if v.get("price"): prix_list.append(float(v["price"]))

tailles_str = ", ".join(sorted(tailles)) if tailles else "N/A"
fluxes_str = ", ".join(sorted(fluxes)) if fluxes else "N/A"
couleurs_str = ", ".join(sorted(couleurs)) if couleurs else "N/A"

prix_str = f"{min(prix_list)} - {max(prix_list)}" if prix_list and min(prix_list) != max(prix_list) else str(min(prix_list)) if prix_list else "N/A"

print("Tailles:", tailles_str)
print("Flux:", fluxes_str)
print("Couleurs:", couleurs_str)
print("Prix:", prix_str)

