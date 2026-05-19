import requests
import json
from bs4 import BeautifulSoup
import re
import csv

def scrape_smoon():
    # 1. Fetch products from JSON API
    print("Fetching products API...")
    url = "https://smoon-lingerie.com/collections/culottes-menstruelles/products.json?limit=250"
    response = requests.get(url)
    
    if response.status_code != 200:
        print(f"Failed to fetch API: {response.status_code}")
        return

    data = response.json()
    products = data.get('products', [])
    print(f"Found {len(products)} products in API.")

    # 2. Fetch HTML to extract additional info like Flux and Review Note
    print("Fetching collection HTML...")
    collection_url = "https://smoon-lingerie.com/collections/culottes-menstruelles"
    html_response = requests.get(collection_url)
    soup = BeautifulSoup(html_response.text, 'html.parser')
    
    # Pre-parse HTML cards to map product handles to Flux and Reviews if possible
    cards = soup.find_all(class_='card--card')
    html_info = {}
    for card in cards:
        link = card.find('a', href=re.compile(r'/products/'))
        if link:
            handle = link['href'].split('/')[-1]
            
            # Extract Flux
            flux = "N/A"
            flux_span = card.find(string=re.compile(r'Moyen|Abondant|Léger|Très abondant|Max', re.I))
            if flux_span:
                flux = flux_span.strip()
            
            # Since Trustpilot reviews are loaded dynamically via JS widget, 
            # we may not find the stars in the static card HTML.
            # But we can try to extract any text that looks like a rating.
            html_info[handle] = {
                'flux': flux
            }

    results = []

    for p in products:
        handle = p['handle']
        title = p['title']
        tags = p['tags']
        
        # Category Inference
        category = "Culotte"
        title_lower = title.lower()
        if "tanga" in title_lower: category = "Tanga"
        elif "string" in title_lower: category = "String"
        elif "shorty" in title_lower: category = "Shorty"
        elif "boxer" in title_lower: category = "Boxer"
        elif "short" in title_lower: category = "Short"
        elif "cycliste" in title_lower: category = "Cycliste"
        elif "serviette" in title_lower: category = "Serviette"
        elif "maillot" in title_lower: category = "Maillot de bain"
        
        # Flux Inference (from handle, title, tags or HTML)
        flux = html_info.get(handle, {}).get('flux', 'N/A')
        if flux == 'N/A':
            if 'flux-moyen' in handle or 'Moyen' in title: flux = 'Moyen'
            elif 'flux-abondant' in handle or 'Abondant' in title: flux = 'Abondant'
            elif 'flux-leger' in handle or 'Léger' in title or 'Leger' in title: flux = 'Léger'
            elif 'flux-tres-abondant' in handle or 'Très abondant' in title: flux = 'Très abondant'
            elif 'max' in title_lower: flux = 'Max'

        # Colors & Sizes from variants
        colors = set()
        sizes = set()
        prices = set()
        for variant in p.get('variants', []):
            if variant.get('price'):
                prices.add(variant['price'])
            
            # In Shopify, option1 is often Color, option2 is often Size, or vice-versa
            opt1 = variant.get('option1')
            opt2 = variant.get('option2')
            
            # Heuristic to separate size vs color
            for opt in [opt1, opt2]:
                if not opt: continue
                # Sizes usually contain S, M, L, XL, 3XL, 34, 36, or formats like "L/40", "10/12 ans"
                if re.search(r'^([0-9]?X?X?S|M|[0-9]?X?X?L|[0-9]{2}|Taille unique|[0-9]{1,2}/[0-9]{1,2}( ans)?.*)$', opt.strip(), re.I) or "/" in opt:
                    sizes.add(opt)
                else:
                    colors.add(opt)
                    
        price = " - ".join(sorted(prices)) if prices else "N/A"
        color_str = ", ".join(sorted(colors)) if colors else "N/A"
        size_str = ", ".join(sorted(sizes)) if sizes else "N/A"
        
        # Note / Review (Trustpilot)
        # Trustpilot widget fetches data dynamically using the product SKU
        # As a static scraper, we note that it's dynamically loaded unless we query Trustpilot's API
        note = "Dynamically loaded (Trustpilot)"

        results.append({
            'Titre': title,
            'Catégorie': category,
            'Flux': flux,
            'Prix': price,
            'Couleurs': color_str,
            'Tailles': size_str,
            'Note (Review)': note,
            'URL': f"https://smoon-lingerie.com/products/{handle}"
        })

    # Save to CSV
    csv_file = 'smoon_products.csv'
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['Titre', 'Catégorie', 'Flux', 'Prix', 'Couleurs', 'Tailles', 'Note (Review)', 'URL'])
        writer.writeheader()
        writer.writerows(results)
    
    print(f"Scraped {len(results)} products successfully into {csv_file}.")

if __name__ == "__main__":
    scrape_smoon()
