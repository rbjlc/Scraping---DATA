import requests
import json
from bs4 import BeautifulSoup
import csv
import re
import time

def scrape_dim():
    print("Fetching products from DIM...")
    url_json = "https://www.dim.fr/collections/culottes-menstruelles/products.json?limit=250"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
    }
    
    response = requests.get(url_json, headers=headers)
    if response.status_code != 200:
        print(f"Failed to fetch JSON. Status code: {response.status_code}")
        return

    products_data = response.json().get('products', [])
    print(f"Found {len(products_data)} products.")

    results = []

    for item in products_data:
        title = item.get('title', '')
        handle = item.get('handle', '')
        body_html = item.get('body_html', '')
        
        title_lower = title.lower()
        body_lower = body_html.lower() if body_html else ""
            
        print(f"Scraping product: {title}")
        
        # 1. Categorie
        categorie = "Autre"
        if "tanga" in title_lower:
            categorie = "Tanga"
        elif "shorty" in title_lower:
            categorie = "Shorty"
        elif "boxer" in title_lower:
            categorie = "Boxer"
        elif "maillot" in title_lower or "bain" in title_lower:
            categorie = "Maillot de bain"
        elif "slip" in title_lower:
            categorie = "Slip"
        elif "culotte" in title_lower or "taille haute" in title_lower or "sans couture" in title_lower:
            categorie = "Culotte"

        # 2. Sizes & Price
        sizes = set()
        prices = []
        for variant in item.get('variants', []):
            # Try to get the size from option1 or option2
            size = variant.get('option1')
            if not size or size == 'Default Title':
                size = variant.get('option2')
            if size and size != 'Default Title':
                sizes.add(size)
            
            price = variant.get('price')
            if price:
                prices.append(float(price))
                
        sizes_str = ", ".join(sorted(list(sizes))) if sizes else "N/A"
        price_str = f"{min(prices)}€" if prices else "N/A"
        if prices and len(set(prices)) > 1:
            price_str += f" - {max(prices)}€"

        # 3. Color
        color = "N/A"
        if "noir" in title_lower: color = "Noir"
        elif "rouge" in title_lower: color = "Rouge"
        elif "bordeaux" in title_lower: color = "Bordeaux"
        elif "rose" in title_lower: color = "Rose"
        elif "vert" in title_lower: color = "Vert"
        elif "bleu" in title_lower: color = "Bleu"
        elif "nude" in title_lower or "chair" in title_lower or "beige" in title_lower: color = "Nude"
        elif "blanc" in title_lower: color = "Blanc"

        # 4. Flux
        flux = "Inconnu"
        if "très abondant" in title_lower:
            flux = "Flux très abondant"
        elif "moyen abondant" in title_lower or "moyen à abondant" in title_lower:
            flux = "Flux moyen à abondant"
        elif "léger à moyen" in title_lower:
            flux = "Flux léger à moyen"
        elif "abondant" in title_lower:
            flux = "Flux abondant"
        elif "moyen" in title_lower:
            flux = "Flux moyen"
        elif "léger" in title_lower:
            flux = "Flux léger"
        else:
            # check body_html
            if "très abondant" in body_lower:
                flux = "Flux très abondant"
            elif "moyen abondant" in body_lower or "moyen à abondant" in body_lower:
                flux = "Flux moyen à abondant"
            elif "léger à moyen" in body_lower:
                flux = "Flux léger à moyen"
            elif "abondant" in body_lower:
                flux = "Flux abondant"
            elif "moyen" in body_lower:
                flux = "Flux moyen"
            elif "léger" in body_lower:
                flux = "Flux léger"

        # 5. Fetch HTML for Note (Review)
        product_url = f"https://www.dim.fr/products/{handle}"
        note = "N/A"
        try:
            html_resp = requests.get(product_url, headers=headers, timeout=10)
            if html_resp.status_code == 200:
                html_content = html_resp.text
                
                # Note (Review)
                rating_match = re.search(r'(\d[\.,]\d+)\s*/\s*5', html_content)
                if rating_match:
                    note = rating_match.group(1).replace(',', '.') + "/5"
                else:
                    schema_match = re.search(r'"ratingValue":\s*"([\d\.]+)"', html_content)
                    if schema_match:
                        note = schema_match.group(1) + "/5"
        except Exception as e:
            print(f"Error scraping {product_url} for reviews: {e}")
            note = "Erreur"

        results.append({
            'Titre': title,
            'Catégorie': categorie,
            'Prix': price_str,
            'Couleur': color,
            'Flux': flux,
            'Tailles': sizes_str,
            'Note': note,
            'Lien': product_url
        })
        time.sleep(0.5) # Be respectful

    # Save to CSV
    csv_file = "dim_products.csv"
    with open(csv_file, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['Titre', 'Catégorie', 'Prix', 'Couleur', 'Flux', 'Tailles', 'Note', 'Lien'])
        writer.writeheader()
        for row in results:
            writer.writerow(row)

    print(f"\nScraping complete! Data saved to {csv_file}")

if __name__ == "__main__":
    scrape_dim()
