"""Example: find stores and get details."""

import os
from action_api import ActionClient

email = os.environ.get("ACTION_EMAIL", "your@email.com")
password = os.environ.get("ACTION_PASSWORD", "your_password")

client = ActionClient()
client.login(email, password)

# Search for stores
results = client.search_stores("Assen")
stores = results["storeSearchV2"]

print(f"Stores near 'Assen':\n")
for s in stores:
    addr = s["address"]
    street = f"{addr['street']} {addr['houseNumber']}{addr.get('houseNumberExtra', '')}"
    print(f"  [{s['id']}] {s['name']}")
    print(f"    {street}, {addr['postalCode']} {addr['city']}\n")
