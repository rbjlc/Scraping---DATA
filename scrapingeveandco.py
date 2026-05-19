import requests
import json
from bs4 import BeautifulSoup
import csv
import re
import time

def scrape_eve_and_co():
    print("Fetching products from Eve & Co...")
    url_json = "https://eve-and-co.com/products.json?limit=250"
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
        
        # We only care about menstrual underwear
        title_lower = title.lower()
        if 'pack' in title_lower or 'mystère' in title_lower or 'carte' in title_lower:
            # Skip pure packs or gift cards if we just want the base products
            # But wait, some products are packs. Let's just process all products that look like underwear.
            pass
            
        print(f"Scraping product: {title}")
        
        # 1. Categorie
        categorie = "Autre"
        if "tanga" in title_lower:
            categorie = "Tanga"
        elif "shorty" in title_lower:
            categorie = "Shorty"
        elif "boxer" in title_lower:
            categorie = "Boxer"
        elif "culotte" in title_lower or "taille haute" in title_lower or "sans couture" in title_lower:
            categorie = "Culotte"
        elif "maillot" in title_lower:
            categorie = "Maillot de bain"

        # 2. Sizes & Price
        sizes = set()
        prices = []
        for variant in item.get('variants', []):
            # option2 is usually the size in their shopify structure, but let's check all options
            size = variant.get('option2')
            if not size or size == 'Default Title':
                size = variant.get('option1')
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
        color = "Noir" # Default color for Eve and Co is usually black unless specified
        if "bleu" in title_lower: color = "Bleu"
        elif "rouge" in title_lower: color = "Rouge"
        elif "bordeaux" in title_lower: color = "Bordeaux"
        elif "rose" in title_lower: color = "Rose"
        elif "vert" in title_lower: color = "Vert"
        elif "paillette" in title_lower: color = "Paillette"

        # 4. Fetch HTML for Flux and Note
        product_url = f"https://eve-and-co.com/products/{handle}"
        try:
            html_resp = requests.get(product_url, headers=headers)
            html_content = html_resp.text
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Flux
            flux = "Inconnu"
            if "Flux abondant" in html_content or "flux abondant" in title_lower:
                flux = "Abondant"
            elif "Flux moyen" in html_content or "flux moyen" in title_lower:
                flux = "Moyen"
            elif "Flux léger" in html_content or "flux léger" in title_lower:
                flux = "Léger"
                
            # Note (Review)
            note = "N/A"
            # Try to find common rating patterns like 4.8/5 or 4.87/5
            rating_match = re.search(r'(\d[\.,]\d+)\s*/\s*5', html_content)
            if rating_match:
                note = rating_match.group(1) + "/5"
            else:
                # Sometimes in structured data
                schema_match = re.search(r'"ratingValue":\s*"([\d\.]+)"', html_content)
                if schema_match:
                    note = schema_match.group(1) + "/5"

        except Exception as e:
            print(f"Error scraping {product_url}: {e}")
            flux = "Erreur"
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
    csv_file = "eve_and_co_products.csv"
    with open(csv_file, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['Titre', 'Catégorie', 'Prix', 'Couleur', 'Flux', 'Tailles', 'Note', 'Lien'])
        writer.writeheader()
        for row in results:
            writer.writerow(row)

    print(f"\nScraping complete! Data saved to {csv_file}")

if __name__ == "__main__":
    scrape_eve_and_co()
