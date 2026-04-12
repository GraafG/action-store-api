"""Example: search products and display results."""

import os
from action_api import ActionClient

email = os.environ.get("ACTION_EMAIL", "your@email.com")
password = os.environ.get("ACTION_PASSWORD", "your_password")

client = ActionClient()
client.login(email, password)

# Search for a product
results = client.search_products("smartfinder")
products = results["searchProducts"]["productResults"]["searchProducts"]
pagination = results["searchProducts"]["productResults"]["pagination"]

print(f"Found {pagination['numberOfResults']} results:\n")
for sp in products:
    p = sp["product"]
    price = p["price"]["current"]["formatted"]
    desc = p["description"]
    href = p.get("href", "")
    name = href.rstrip("/").split("/")[-1].replace("-", " ").title() if href else "?"
    print(f"  {price:>10}  {name}")
    print(f"  {'':>10}  {desc}\n")

# Most expensive products
print("\n--- Top 10 most expensive ---\n")
results = client.search_products("*", sort_by="PRICE_DESC")
for sp in results["searchProducts"]["productResults"]["searchProducts"][:10]:
    p = sp["product"]
    price = p["price"]["current"]["formatted"]
    href = p.get("href", "")
    name = href.rstrip("/").split("/")[-1].replace("-", " ").title() if href else "?"
    print(f"  {price:>10}  {name}")
