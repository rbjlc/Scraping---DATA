import json

with open("/Users/c/.gemini/antigravity/brain/1f7abd9d-487d-436f-9505-bb94b1ae70ac/.system_generated/steps/12/content.md", "r") as f:
    lines = f.readlines()
    json_str = "".join(lines[4:])
    data = json.loads(json_str)

products = data.get("products", [])
print(f"Total products: {len(products)}")

for p in products[:10]:
    title = p["title"]
    print(f"Title: {title}")
    options = p.get("options", [])
    for opt in options:
        print(f"  Option: {opt['name']} -> {opt['values'][:2]}...")
    
    # let's look at the first variant
    v = p.get("variants", [])[0]
    print(f"  Variant 1: {v['title']} (opt1: {v.get('option1')}, opt2: {v.get('option2')}, opt3: {v.get('option3')})")
