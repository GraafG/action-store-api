"""Example: view and manage favorite lists."""

import os

from action_api import ActionClient

email = os.environ.get("ACTION_EMAIL", "your@email.com")
password = os.environ.get("ACTION_PASSWORD", "your_password")

client = ActionClient()
client.login(email, password)

# Get all favorite lists
data = client.get_favorite_lists()
lists = data["lists"]
max_items = data["maxProductsPerList"]

print(f"Favorite lists (max {max_items} products per list):\n")

for lst in lists:
    default = " (default)" if lst["isDefault"] else ""
    print(f"  📋 {lst['name']}{default}")
    print(f"     ID: {lst['id']}")
    print(f"     Modified: {lst['lastModifiedDateTime']}")

    items = client.get_favorite_list_items(lst["id"])
    print(f"     Items: {len(items)}")
    for item in items[:5]:
        p = item["product"]
        price = p["price"]["current"]["formatted"] if p.get("price") else "?"
        struck = " ✓" if item["isStruckThrough"] else ""
        print(f"       - {p['description']} ({price}){struck}")
    if len(items) > 5:
        print(f"       ... and {len(items) - 5} more")
    print()
