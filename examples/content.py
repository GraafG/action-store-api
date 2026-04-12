"""Example: get weekly deals and leaflet URLs."""

import os

from action_api import ActionClient

email = os.environ.get("ACTION_EMAIL", "your@email.com")
password = os.environ.get("ACTION_PASSWORD", "your_password")

client = ActionClient()
client.login(email, password)

# Get leaflet/folder URLs
leaflets = client.get_leaflet_urls()
print("\U0001f4f0 Leaflet URLs:\n")
print(f"  This week's deals:  {leaflets.get('weekdeals', '-')}")
print(f"  Next week's deals:  {leaflets.get('nextWeekdeals', '-')}")
print(f"  Presents:           {leaflets.get('presents', '-')}")

# Get this week's promotion info
print("\n\U0001f3f7\ufe0f  Promotions:\n")
deals = client.get_weekdeals(week_offset=0)
promo = deals["promotion"]
print(f"  Current: {promo['label']} ({promo['startDate']} \u2192 {promo['endDate']})")
next_promo = deals.get("nextPromotion")
if next_promo:
    print(f"  Next:    {next_promo['label']}")

# Category menu
print("\n\U0001f4c2 Categories:\n")
menu = client.get_category_menu()
for cat in menu["categories"]:
    print(f"  {cat['name']}")
    for sub in cat.get("subCategories", [])[:3]:
        print(f"    └─ {sub['name']}")
    if len(cat.get("subCategories", [])) > 3:
        print(f"    └─ ... ({len(cat['subCategories'])} total)")
