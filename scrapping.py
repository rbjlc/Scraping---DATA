import requests
import csv
import time
from bs4 import BeautifulSoup
import json

# URL modifiée pour cibler le fichier JSON natif de Réjeanne
BASE_URL = "https://www.rejeanne-underwear.com/products.json?limit=250&page={}"
NB_PAGES = 3
# Set this to True to keep only menstrual underwear (culotte, tanga, shorty, string, boxer, maillot menstruel...)
ONLY_MENSTRUAL = True

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

with open("rejeanne_produits.csv", "w", newline="", encoding="utf-8") as fichier:
    writer = csv.writer(fichier)
    writer.writerow(["nom", "prix", "flux_tags", "flux", "categorie", "couleurs", "tailles", "note", "nombre_avis", "disponibilite", "lien", "page"])

    for numero_page in range(1, NB_PAGES + 1):
        url = BASE_URL.format(numero_page)
        print(f"Scraping page {numero_page}...")

        response = requests.get(url, headers=headers)
        print("Statut HTTP :", response.status_code)

        # Sécurité : vérifier que la page existe et renvoie bien un statut 200
        if response.status_code != 200:
            print("Erreur ou fin des pages. Arrêt de la boucle.")
            break

        # Extraction des produits depuis le JSON
        produits = response.json().get("products", [])
        print(f"Produits trouvés : {len(produits)}")
        
        # S'il n'y a plus de produits sur la page, on arrête la boucle
        if not produits:
            break

        for p in produits:
            nom = p.get("title", "")
            # prepare texts and simple fields for filtering
            # prix: prendre le prix du premier variant
            prix = p.get("variants", [{}])[0].get("price", "")
            # raw tags as text
            tags_join = ", ".join(p.get("tags", [])) if p.get("tags") else ""
            tags_text = tags_join.lower()
            title_text = p.get("title", "").lower()
            body_html = p.get("body_html", "").lower()
            combined = tags_text + " " + title_text + " " + body_html

            # flux: compute a three-level label (faible, normal, intense) from tags/title/description
            abundance_keywords_intense = ["abond", "abondant", "fort", "intense", "heavy", "max", "plus"]
            abundance_keywords_normal = ["normal", "moyen", "medium", "standard"]
            abundance_keywords_faible = ["leger", "léger", "light", "faible", "mini"]

            flux_level = "normal"
            if any(kw in combined for kw in abundance_keywords_intense):
                flux_level = "intense"
            elif any(kw in combined for kw in abundance_keywords_faible):
                flux_level = "faible"
            elif any(kw in combined for kw in abundance_keywords_normal):
                flux_level = "normal"

            # final values
            flux = flux_level

            # catégorie : product_type ou fallback tags, normaliser vers {culotte, tanga, string, shorty, boxer, soutien-gorge, maillot, body, autre}
            raw_cat = (p.get("product_type") or ", ".join(p.get("tags", [])) or "").lower()
            cat_map = {
                "culotte": "culotte",
                "tanga": "tanga",
                "string": "string",
                "shorty": "shorty",
                "boxer": "boxer",
                "soutien": "soutien-gorge",
                "brassière": "soutien-gorge",
                "maillot": "maillot",
                "body": "body",
                "leggings": "legging",
                "legging": "legging",
                "top": "top",
            }
            categorie = "autre"
            for k, v in cat_map.items():
                if k in raw_cat:
                    categorie = v
                    break
            # fallback: try title words
            if categorie == "autre":
                t = title_text
                for k, v in cat_map.items():
                    if k in t:
                        categorie = v
                        break

            # Filtrer : garder uniquement les sous-vêtements menstruels si demandé
            # whitelist categories that are considered menstrual underwear
            whitelist = {"culotte", "tanga", "string", "shorty", "boxer", "body"}
            # blacklist categories/tags that are swimwear / accessories
            blacklist_categories = {"maillot", "top", "bandeau", "pochette", "cadeau"}
            blacklist_tag_keywords = ["bain", "swim", "maillot-de-bain", "baignade"]

            is_menstrual = False
            # if category is in whitelist -> likely menstrual
            if categorie in whitelist:
                is_menstrual = True
            # else if text explicitly mentions menstru -> accept
            elif "menstru" in combined:
                is_menstrual = True

            # If category is in blacklist or tags indicate 'bain' and there is no explicit 'menstru', reject
            lower_combined = combined
            is_blacklisted = False
            if categorie in blacklist_categories:
                is_blacklisted = True
            for kw in blacklist_tag_keywords:
                if kw in tags_text or kw in lower_combined:
                    is_blacklisted = True
                    break

            if is_blacklisted and "menstru" not in combined:
                is_menstrual = False

            if ONLY_MENSTRUAL and not is_menstrual:
                print(f"Produit non menstruel ignoré: {nom}")
                continue

            # If we reach here, product is considered menstrual — now print full details
            print(f"Nom : {nom}")
            print(f"Prix : {prix}")
            print(f"Flux : {flux}")
            print(f"Categorie : {categorie}")

            # couleurs et tailles : chercher dans les options ou dans les variants
            options = p.get("options", [])
            colors = []
            sizes = []

            # déterminer quel index d'option correspond à la couleur / taille
            color_option_indexes = []
            size_option_indexes = []
            for idx, opt in enumerate(options):
                name = opt.get("name", "").lower()
                if "color" in name or "couleur" in name or "coloris" in name:
                    color_option_indexes.append(idx)
                if "size" in name or "taille" in name:
                    size_option_indexes.append(idx)

            # parcourir les variants pour récupérer valeurs uniques
            for v in p.get("variants", []):
                # variant option keys are option1, option2, option3
                for idx in color_option_indexes:
                    key = f"option{idx+1}"
                    val = v.get(key)
                    if val and val not in colors:
                        colors.append(val)
                for idx in size_option_indexes:
                    key = f"option{idx+1}"
                    val = v.get(key)
                    if val and val not in sizes:
                        sizes.append(val)

            # Fallback: si aucune option nommée couleur/size, try to infer from option names
            if not colors and options:
                # try common first option values as colors
                maybe_colors = options[0].get("values", []) if options else []
                for c in maybe_colors:
                    if c and c not in colors:
                        colors.append(c)

            if not sizes and len(options) > 1:
                maybe_sizes = options[1].get("values", [])
                for s in maybe_sizes:
                    if s and s not in sizes:
                        sizes.append(s)

            couleurs = ", ".join(colors) if colors else "N/A"
            tailles = ", ".join(sizes) if sizes else "N/A"
            print(f"Couleurs : {couleurs}")
            print(f"Tailles : {tailles}")

            dispo = "En stock" if p.get("variants", [{}])[0].get("available") else "Épuisé"
            print(f"Disponibilité : {dispo}")

            lien = "https://www.rejeanne-underwear.com/products/" + p.get("handle", "")
            print(f"Lien : {lien}")

            # Récupérer la note et le nombre d'avis depuis la page produit (JSON-LD aggregateRating si présent)
            note = "N/A"
            review_count = "0"
            try:
                resp_prod = requests.get(lien, headers=headers, timeout=10)
                if resp_prod.status_code == 200:
                    soup = BeautifulSoup(resp_prod.text, "html.parser")
                    # chercher les scripts JSON-LD
                    for script in soup.find_all("script", type="application/ld+json"):
                        try:
                            data = json.loads(script.string or "{}")
                        except Exception:
                            continue
                        # data peut être une liste ou un dict
                        items = data if isinstance(data, list) else [data]
                        for item in items:
                            if item.get("@type") == "Product":
                                agg = item.get("aggregateRating") or {}
                                if agg:
                                    note = agg.get("ratingValue", note)
                                    review_count = agg.get("reviewCount", review_count)
                                    break
                        if note != "N/A":
                            break
            except Exception as e:
                print(f"Impossible de récupérer la page produit pour la note: {e}")

            print(f"Note : {note} ({review_count} avis)")

            writer.writerow([nom, prix, tags_join, flux, categorie, couleurs, tailles, note, review_count, dispo, lien, numero_page])
            print("---")

        time.sleep(1)

print("Scraping terminé ! Fichier rejeanne_produits.csv créé.")