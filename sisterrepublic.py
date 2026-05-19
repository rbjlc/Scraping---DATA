import requests
import csv
import time

BASE_URL = "https://www.sistersrepublic.com/collections/all/products.json?limit=250&page={}"
NB_PAGES = 3

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

with open("sistersrepublic_produits.csv", "w", newline="", encoding="utf-8") as fichier:
    writer = csv.writer(fichier)

    writer.writerow(["nom", "categorie", "prix", "flux", "couleur", "tailles", "note", "disponibilite", "lien", "page"])

    for numero_page in range(1, NB_PAGES + 1):
        url = BASE_URL.format(numero_page)
        print(f"Scraping page {numero_page}...")

        response = requests.get(url, headers=headers)
        print("Statut HTTP :", response.status_code)
        
        if response.status_code != 200:
            print("Erreur lors de la requête.")
            break

        produits = response.json().get("products", [])
        print(f"Produits trouvés : {len(produits)}")

        if not produits:
            print("Plus de produits, arrêt.")
            break

        for p in produits:
            nom = p["title"]
            

            mots_exclus = ['abonnement', 'maillot', 'bouillotte', 'sculptant', 'brassière', 'carte cadeau', 'ceinture', 'chaussettes', 'pochette', 'order protect', 'savon', 'sisters 4 life', 'sisters for life', 'serviettes', 'lavage', 'détachant', 'cycliste']
            if any(mot in nom.lower() for mot in mots_exclus):
                continue

            print(f"Nom : {nom}")

            # Catégorie
            categorie = "Autre"
            nom_lower = nom.lower()
            if "tanga" in nom_lower: categorie = "Tanga"
            elif "culotte" in nom_lower: categorie = "Culotte"
            elif "boxer" in nom_lower: categorie = "Boxer"
            elif "shorty" in nom_lower: categorie = "Shorty"
            elif "pack" in nom_lower or "duo" in nom_lower or "ensemble" in nom_lower: categorie = "Pack / Ensemble"
            print(f"Catégorie : {categorie}")


            options = p.get("options", [])
            taille_opt, flux_opt, couleur_opt = None, None, None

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
            en_stock = False

            for v in p.get("variants", []):
                if taille_opt and v.get(taille_opt): tailles.add(v[taille_opt])
                if flux_opt and v.get(flux_opt): fluxes.add(v[flux_opt])
                if couleur_opt and v.get(couleur_opt): couleurs.add(v[couleur_opt])
                if v.get("price"): prix_list.append(float(v["price"]))
                if v.get("available"): en_stock = True

            tailles_str = ", ".join(sorted(tailles)) if tailles else "N/A"
            fluxes_str = ", ".join(sorted(fluxes)) if fluxes else "N/A"
            couleurs_str = ", ".join(sorted(couleurs)) if couleurs else "N/A"
            
            if prix_list:
                prix = f"{min(prix_list)} - {max(prix_list)}" if min(prix_list) != max(prix_list) else str(min(prix_list))
            else:
                prix = "N/A"


            note = "N/A"

            print(f"Prix : {prix}")
            print(f"Flux : {fluxes_str}")
            print(f"Couleurs : {couleurs_str}")
            print(f"Tailles : {tailles_str}")
            print(f"Note : {note}")

            dispo = "En stock" if en_stock else "Épuisé"
            print(f"Disponibilité : {dispo}")

            lien = "https://www.sistersrepublic.com/products/" + p["handle"]
            print(f"Lien : {lien}")

            writer.writerow([nom, categorie, prix, fluxes_str, couleurs_str, tailles_str, note, dispo, lien, numero_page])
            print("---")

        time.sleep(1)

print("Scraping terminé ! Fichier sistersrepublic_produits.csv créé.")