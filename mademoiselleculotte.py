import urllib.request
import json
import csv
import time
import re

BASE_URL = "https://mademoiselleculotte.com/collections/all/products.json?limit=250&page={}"
NB_PAGES = 3

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

def extract_text_from_html(html_content):
    if not html_content:
        return ""
    return re.sub(r'<[^>]+>', ' ', html_content).lower()

with open("mademoiselleculotte_produits.csv", "w", newline="", encoding="utf-8") as fichier:
    writer = csv.writer(fichier)

    # Added Brand column just in case, but let's stick to the requested ones precisely:
    # "nom catégorie prix flux couleur taille note disponibilité lien et page"
    writer.writerow(["nom", "categorie", "prix", "flux", "couleur", "taille", "note", "disponibilite", "lien", "page"])

    for numero_page in range(1, NB_PAGES + 1):
        url = BASE_URL.format(numero_page)
        print(f"Scraping page {numero_page}...")

        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req) as response:
                print("Statut HTTP :", response.status)
                if response.status != 200:
                    print("Erreur lors de la requête.")
                    break
                data = json.loads(response.read().decode('utf-8'))
        except Exception as e:
            print(f"Erreur: {e}")
            break

        produits = data.get("products", [])
        print(f"Produits trouvés : {len(produits)}")

        if not produits:
            print("Plus de produits, arrêt.")
            break

        for p in produits:
            nom = p["title"]
            nom_lower = nom.lower()

            mots_exclus = ['abonnement', 'maillot', 'bain', 'bouillotte', 'sculptant', 'brassière', 'carte cadeau', 'ceinture', 'chaussettes', 'pochette', 'order protect', 'savon', 'sisters 4 life', 'sisters for life', 'serviettes', 'lavage', 'détachant', 'cycliste', 'filet', 'pads', 'patch', 'pochon', 'trousse']
            if any(mot in nom_lower for mot in mots_exclus):
                continue

            print(f"Nom : {nom}")

            # Catégorie
            categorie = "Autre"
            # detection de pack
            if "pack" in nom_lower or " lot " in nom_lower or "lot de" in nom_lower or "+" in nom_lower or re.search(r'\b[2-9]\s+', nom_lower):
                categorie = "Pack / Ensemble"
            elif "tanga" in nom_lower: categorie = "Tanga"
            elif "culotte" in nom_lower: categorie = "Culotte"
            elif "boxer" in nom_lower: categorie = "Boxer"
            elif "shorty" in nom_lower: categorie = "Shorty"
            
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
                elif "couleur" in name or "color" in name or "motif" in name or "style" in name:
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
            couleurs_str = ", ".join(sorted(couleurs)) if couleurs else "N/A"
            
            if prix_list:
                prix = f"{min(prix_list)} - {max(prix_list)}" if min(prix_list) != max(prix_list) else str(min(prix_list))
            else:
                prix = "N/A"

            # Fallback for flow
            if not fluxes:
                description_text = extract_text_from_html(p.get("body_html", ""))
                search_text = nom_lower + " " + description_text
                
                if "abondant" in search_text:
                    fluxes.add("Abondant")
                if "moyen" in search_text or "modéré" in search_text or "modere" in search_text:
                    fluxes.add("Moyen / Modéré")
                if "léger" in search_text or "leger" in search_text:
                    fluxes.add("Léger")
                    
            fluxes_str = ", ".join(sorted(fluxes)) if fluxes else "N/A"

            lien = "https://mademoiselleculotte.com/products/" + p["handle"]

            # Fetch product page to get rating
            note = "N/A"
            try:
                req_prod = urllib.request.Request(lien, headers=headers)
                with urllib.request.urlopen(req_prod) as prod_res:
                    if prod_res.status == 200:
                        prod_html = prod_res.read().decode('utf-8')
                        # Search for loox rating in HTML
                        match_rating = re.search(r'MetafieldLooxRating\s*=\s*"([0-9.]+)"', prod_html)
                        if not match_rating:
                            match_rating = re.search(r'data-rating="([0-9.]+)"', prod_html)
                        if not match_rating:
                            match_rating = re.search(r'data-loox-rating=[\'"]([0-9.]+)[\'"]', prod_html)
                            
                        if match_rating:
                            note = match_rating.group(1) + "/5"
            except Exception as e:
                print(f"Erreur recupération note pour {nom}: {e}")

            dispo = "En stock" if en_stock else "Épuisé"

            writer.writerow([nom, categorie, prix, fluxes_str, couleurs_str, tailles_str, note, dispo, lien, numero_page])
            print("---")

        time.sleep(1)

print("Scraping terminé ! Fichier mademoiselleculotte_produits.csv créé.")
