# Action API

Unofficial Python client and GraphQL explorer for the Action store API. Reverse-engineered from the Android app.

## Setup

```bash
pip install -e .
pip install flask   # or: pip install action-api[explorer]
```

Set your credentials via environment variables:

```bash
export ACTION_EMAIL="your@email.com"
export ACTION_PASSWORD="your_password"
```

## Quick Start

```python
from action_api import ActionClient

client = ActionClient()
client.login("your@email.com", "your_password")

# Get your profile
user = client.get_current_user()
print(user["firstName"])

# Fetch all receipts
receipts = client.get_all_receipts()

# Search products
results = client.search_products("smartfinder")
for product in results["products"]:
    print(product["description"], product["price"]["current"]["formatted"])

# Most expensive products
expensive = client.search_products("*", sort_by="PRICE_DESC")

# Find stores
stores = client.search_stores("Amsterdam")

# Get your favorite lists
favorites = client.get_favorite_lists()
```

## Supported Countries

Action operates across **15 countries** with 17 supported locales. Set the locale when creating the client to get
localized content (leaflets, store names, product descriptions):

```python
# Netherlands (default)
client = ActionClient(locale="nl-NL")

# Germany
client = ActionClient(locale="de-DE")

# France
client = ActionClient(locale="fr-FR")
```

| Locale | Country | Currency | Leaflet domain |
|---|---|---|---|
| `nl-NL` | 🇳🇱 Netherlands | EUR | nl.publications.action.com |
| `de-DE` | 🇩🇪 Germany | EUR | de.publications.action.com |
| `fr-FR` | 🇫🇷 France | EUR | fr.publications.action.com |
| `nl-BE` | 🇧🇪 Belgium (Dutch) | EUR | be.publications.action.com |
| `fr-BE` | 🇧🇪 Belgium (French) | EUR | bewa.publications.action.com |
| `de-AT` | 🇦🇹 Austria | EUR | at.publications.action.com |
| `pl-PL` | 🇵🇱 Poland | EUR | pl.publications.action.com |
| `es-ES` | 🇪🇸 Spain | EUR | es.publications.action.com |
| `it-IT` | 🇮🇹 Italy | EUR | it.publications.action.com |
| `pt-PT` | 🇵🇹 Portugal | EUR | pt.publications.action.com |
| `cs-CZ` | 🇨🇿 Czech Republic | EUR | cz.publications.action.com |
| `sk-SK` | 🇸🇰 Slovakia | EUR | — |
| `hr-HR` | 🇭🇷 Croatia | EUR | — |
| `ro-RO` | 🇷🇴 Romania | EUR | — |
| `de-CH` | 🇨🇭 Switzerland (DE) | CHF | — |
| `fr-CH` | 🇨🇭 Switzerland (FR) | CHF | — |
| `fr-LU` | 🇱🇺 Luxembourg | EUR | — |

> **Note:** The API endpoint is the same for all countries. Only the `Accept-Language`
> header changes. Your account works across all locales — you'll see local stores,
> leaflets, and promotions for the selected country.

## GraphQL Explorer

A web-based playground for exploring the API interactively:

```bash
python explorer.py
```

Then open http://127.0.0.1:5000. Login with your Action account, pick a query from the sidebar, edit variables, and hit **▶ Run** (or Ctrl+Enter).

![explorer](https://img.shields.io/badge/GraphQL-Explorer-e63e11?style=for-the-badge)

## API Reference

### Auth
| Method | Description |
|---|---|
| `client.login(email, password)` | Login and store tokens |
| `client.refresh_token()` | Refresh expired access token |
| `client.forgot_password(email)` | Send password reset email |
| `client.change_password(current, new)` | Change password |
| `client.delete_account()` | Delete account |

### Account
| Method | Description |
|---|---|
| `client.get_current_user()` | Get profile (name, email, loyalty card) |
| `client.update_user_data(first, last, dob)` | Update name/DOB |
| `client.get_preferences()` | Get newsletter preferences |
| `client.update_preferences(**kwargs)` | Update preferences |
| `client.get_customer_interests()` | Get personal interests |
| `client.save_customer_interests(items)` | Update interests |

### Receipts
| Method | Description |
|---|---|
| `client.get_receipts(offset=None)` | Get one page of receipts |
| `client.get_all_receipts()` | Fetch all receipts (auto-paginated) |
| `client.get_receipt(receipt_id)` | Full receipt with products, VAT, barcode |

### Products
| Method | Description |
|---|---|
| `client.search_products(term, sort_by)` | Search products. Sort: `PRICE_ASC`, `PRICE_DESC`, or `None` (relevance) |
| `client.search_with_suggestions(term)` | Search with autocomplete |
| `client.get_product(code)` | Product details by article code |
| `client.get_product_by_ean(ean)` | Lookup by EAN barcode |
| `client.get_products_by_codes(codes)` | Batch lookup |
| `client.get_related_products(code)` | Related products |

### Favorites
| Method | Description |
|---|---|
| `client.get_favorite_lists()` | All favorite lists |
| `client.get_favorite_list_items(list_id)` | Products on a list |
| `client.rename_favorite_list(id, name, created_at)` | Rename list |
| `client.update_favorite_list_items(id, products)` | Add/remove products |
| `client.delete_favorite_list(list_id)` | Delete list |
| `client.share_favorite_list(list_id)` | Share → get shared ID |

### Stores
| Method | Description |
|---|---|
| `client.search_stores(query)` | Search stores by location |
| `client.get_store(store_id)` | Store details |
| `client.get_place_suggestions(query)` | Place autocomplete |

### Content
| Method | Description |
|---|---|
| `client.get_weekdeals(week_offset=0)` | Weekly deals & promotions |
| `client.get_leaflet_urls()` | Folder/leaflet PDF URLs |
| `client.get_category_menu()` | Full category tree |
| `client.get_new_products_page()` | New products |

### Loyalty Games
| Method | Description |
|---|---|
| `client.get_active_campaign(game_type)` | Active game campaign |
| `client.get_tickets(game_type)` | Your game tickets |
| `client.get_participate_question(game_type)` | Quiz question |

### Notifications
| Method | Description |
|---|---|
| `client.register_device(token)` | Register device for push |
| `client.get_subscriptions(token)` | Current subscriptions |
| `client.subscribe(name, token)` | Subscribe to topic |
| `client.unsubscribe(name, token)` | Unsubscribe from topic |

## Raw Queries

You can also execute arbitrary GraphQL:

```python
data = client.execute_raw("""
  query {
    receiptList {
      receipts { id dateTime price { total } }
    }
  }
""")
```

## Examples

See the `examples/` folder:
- `receipts.py` — Fetch and display all receipts
- `search_products.py` — Search products, find most expensive items
- `stores.py` — Find stores
- `favorites.py` — View favorite lists
- `content.py` — Weekly deals, leaflets, categories

## Technical Details

- **API Endpoint:** `https://gateway.action.com/api/gateway`
- **Protocol:** GraphQL (Apollo Server)
- **Auth:** Email/password → JWT access token + refresh token
- **Rate Limit:** ~10 requests/second, exponential backoff built in
