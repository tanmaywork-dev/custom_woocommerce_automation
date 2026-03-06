import pandas as pd
import requests
import time

# WooCommerce API creds
web_url = "https://xyz_your_url.com"
api_url = f"{web_url}/wp-json/wc/v3/products"
consumer_key = "ck"
consumer_secret = "cs"

# Load final data
data_df = pd.read_csv('data.csv')

# Load brand mappings
brands_df = pd.read_csv('brands.csv')
brand_name_to_id = dict(zip(brands_df['brand_name'], brands_df['id']))

# Attribute columns (option_id columns)
attribute_columns = [
    'seeds_flowering_type',
    'seeds_feminised',
    'seeds_thc_filter',
    'seeds_cbd_filter',
    'seeds_plant_height',
    'seeds_taste_filter',
    'seeds_effect_filter_2'
]

# Attribute IDs mapping
attribute_id_map = {
    'seeds_flowering_type': 2,
    'seeds_feminised': 3,
    'seeds_thc_filter': 4,
    'seeds_cbd_filter': 5,
    'seeds_plant_height': 6,
    'seeds_taste_filter': 7,
    'seeds_effect_filter_2': 8
}


grouped = data_df.groupby(['base_name', 'brand'])

for (base_name, brand_id), group in grouped:
    try:
        if len(group) > 1:
            parent_row = group.iloc[0]

            categories = []
            if pd.notna(parent_row['cat']):
                cat_ids = [int(cid) for cid in str(parent_row['cat']).split('|') if cid]
                categories = [{"id": cid} for cid in cat_ids]

            attributes = [{
                "id": 9,
                "variation": True,
                "visible": True,
                "options": sorted(group['pack_size'].astype(str).unique().tolist())
            }]

            for attr_col in attribute_columns:
                option_id = parent_row.get(f"{attr_col}_option_id", 0)
                if option_id and option_id != 0:
                    attributes.append({
                        "id": attribute_id_map[attr_col],
                        "visible": True,
                        "options": [str(option_id)]
                    })

            brand_name = parent_row['brand']
            brand_tax_id = brand_name_to_id.get(brand_name)
            brands = [{"id": brand_tax_id}] if brand_tax_id else []

            if parent_row['image_new'] != "nalla":
                images = [{"src": parent_row['image_new']}]
            elif pd.notna(parent_row['base_image']):
                images = [{"src": parent_row['base_image']}]
            else:
                images = []

            payload = {
                "name": parent_row['name'],
                "type": "variable",
                "description": str(parent_row['long_description']),
                "short_description": str(parent_row['description']),
                "categories": categories,
                "images": images,
                "attributes": attributes,
                "brands": brands
            }

            response = requests.post(
                api_url,
                auth=(consumer_key, consumer_secret),
                json=payload,
                timeout=100
            )
            parent_product = response.json()

            if 'id' in parent_product:
                parent_id = parent_product['id']
                print(f"[+] Created variable product: {base_name} [{parent_id}]")

                for _, row in group.iterrows():
                    if row['image_new'] != "nalla":
                        images = [{"src": row['image_new']}]
                    elif pd.notna(row['base_image']):
                        images = [{"src": row['base_image']}]
                    else:
                        images = []

                    variation_payload = {
                        "regular_price": str(row['price']),
                        "sku": row['sku'],
                        "attributes": [{
                            "id": 9,
                            "option": str(row['pack_size'])
                        }],
                        
                        # "image": images[0] if images else None
                    }

                    var_response = requests.post(
                        f"{api_url}/{parent_id}/variations",
                        auth=(consumer_key, consumer_secret),
                        json=variation_payload,
                        timeout=50
                    )

                    if var_response.status_code in [200, 201]:
                        print(f"===> [+] Variation uploaded: {row['sku']}")
                    else:
                        print(f"===> [-] Variation failed: {row['sku']} | {var_response.text}")

                    time.sleep(1)

            else:
                print(f"[-] Failed to create variable product: {base_name} | {response.text}")

        else:
            row = group.iloc[0]

            categories = []
            if pd.notna(row['cat']):
                cat_ids = [int(cid) for cid in str(row['cat']).split('|') if cid]
                categories = [{"id": cid} for cid in cat_ids]

            attributes = []
            for attr_col in attribute_columns:
                option_id = row.get(f"{attr_col}_option_id", 0)
                if option_id and option_id != 0:
                    attributes.append({
                        "id": attribute_id_map[attr_col],
                        "visible": True,
                        "options": [str(option_id)]
                    })

            brand_name = row['brand']
            brand_tax_id = brand_name_to_id.get(brand_name)
            brands = [{"id": brand_tax_id}] if brand_tax_id else []

            if row['image_new'] != "nalla":
                images = [{"src": row['image_new']}]
            elif pd.notna(row['base_image']):
                images = [{"src": row['base_image']}]
            else:
                images = []

            payload = {
                "name": row['name'],
                "type": "simple",
                "sku": row['sku'],
                "regular_price": str(row['price']),
                "description": str(row['long_description']),
                "short_description": str(row['description']),
                "categories": categories,
                "images": images,
                "attributes": attributes,
                "brands": brands
            }

            response = requests.post(
                api_url,
                auth=(consumer_key, consumer_secret),
                json=payload,
                timeout=100
            )

            if response.status_code in [200, 201]:
                print(f"[+] Uploaded simple product: {row['name']}")
            else:
                print(f"[-] Simple product failed: {row['name']} | {response.text}")

            time.sleep(1)

    except Exception as e:
        print(f"[!] Error processing {base_name}: {e}")

print("[+] All products processed.")
