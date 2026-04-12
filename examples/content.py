"""Example: get weekly deals and leaflet URLs."""

import os
from action_api import ActionClient

email = os.environ.get("ACTION_EMAIL", "your@email.com")
password = os.environ.get("ACTION_PASSWORD", "your_password")

client = ActionClient()
client.login(email, password)

# Get leaflet/folder URLs
leaflets = client.get_leaflet_urls()
urls = leaflets["cmsLeafletUrls"]
print("📰 Leaflet URLs:\n")
print(f"  This week's deals:  {urls.get('weekdeals', '-')}")
print(f"  Next week's deals:  {urls.get('nextWeekdeals', '-')}")
print(f"  Presents:           {urls.get('presents', '-')}")

# Get this week's promotion info
print("\n🏷️  Promotions:\n")
deals = client.get_weekdeals(week_offset=0)
promo = deals["weekdeals"]["promotion"]
print(f"  Current: {promo['label']} ({promo['startDate']} → {promo['endDate']})")
next_promo = deals["weekdeals"].get("nextPromotion")
if next_promo:
    print(f"  Next:    {next_promo['label']}")

# Category menu
print("\n📂 Categories:\n")
menu = client.get_category_menu()
for cat in menu["categoryMenu"]["categories"]:
    print(f"  {cat['name']}")
    for sub in cat.get("subCategories", [])[:3]:
        print(f"    └─ {sub['name']}")
    if len(cat.get("subCategories", [])) > 3:
        print(f"    └─ ... ({len(cat['subCategories'])} total)")
