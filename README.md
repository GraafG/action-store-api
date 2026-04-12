# action-store

Unofficial Python client for the [Action](https://www.action.com) discount store API.
Reverse-engineered from the Android app. Covers receipts, products, stores, favorites, and more — across all 15 countries where Action operates.

[![CI](https://github.com/GraafG/action-store-api/actions/workflows/ci.yml/badge.svg)](https://github.com/GraafG/action-store-api/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-e63e11.svg)](https://www.python.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

## Install

```bash
pip install -e .
```

Set your Action account credentials:

```bash
export ACTION_EMAIL="your@email.com"
export ACTION_PASSWORD="your_password"
```

## Quick Start

```python
from action_api import ActionClient

client = ActionClient()
client.login("your@email.com", "your_password")

# Your profile
user = client.get_current_user()
print(user["firstName"])

# All your digital receipts (auto-paginated)
receipts = client.get_all_receipts()

# Search products — sort by price, paginate
results = client.search_products("airfryer", sort_by="PRICE_DESC")
for product in results["products"]:
    print(product["description"], product["price"]["current"]["formatted"])

# Find stores near a city
stores = client.search_stores("Amsterdam")

# Weekly deals & leaflet PDFs
deals = client.get_weekdeals()
leaflets = client.get_leaflet_urls()

# Your favorite lists
favorites = client.get_favorite_lists()

# Arbitrary GraphQL
data = client.execute_raw("query { currentUser { email } }")
```

## Countries

Action operates across **15 countries**. Set the locale to get localized content:

```python
client = ActionClient(locale="de-DE")  # Germany
client = ActionClient(locale="fr-FR")  # France
client = ActionClient(locale="pl-PL")  # Poland
```

| Locale | Country | Currency | Leaflet |
|---|---|---|---|
| `nl-NL` | 🇳🇱 Netherlands | EUR | nl.publications.action.com |
| `de-DE` | 🇩🇪 Germany | EUR | de.publications.action.com |
| `fr-FR` | 🇫🇷 France | EUR | fr.publications.action.com |
| `nl-BE` | 🇧🇪 Belgium (NL) | EUR | be.publications.action.com |
| `fr-BE` | 🇧🇪 Belgium (FR) | EUR | bewa.publications.action.com |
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

The API endpoint is the same for all countries — only the `Accept-Language` header changes.

## GraphQL Explorer

Interactive web-based playground for exploring the API:

```bash
pip install flask  # or: pip install -e ".[explorer]"
python explorer.py
```

Open http://127.0.0.1:5000 — login, pick a query from the sidebar, hit **RUN** (or Ctrl+Enter).

## API Reference

### Auth
| Method | Description |
|---|---|
| `login(email, password)` | Login → stores tokens automatically |
| `refresh_token()` | Refresh expired token (also auto-refreshes on 401) |
| `forgot_password(email)` | Send password reset email |
| `change_password(current, new)` | Change password |
| `delete_account()` | Delete account permanently |

### Account
| Method | Description |
|---|---|
| `get_current_user()` | Profile: name, email, DOB, loyalty card |
| `update_user_data(first, last, dob)` | Update name/DOB |
| `get_preferences()` | Newsletter/marketing preferences |
| `update_preferences(**kwargs)` | Update preferences |
| `get_customer_interests()` | Personal interests |
| `save_customer_interests(items)` | Update interests |

### Receipts
| Method | Description |
|---|---|
| `get_receipts(offset=None)` | One page of receipts |
| `get_all_receipts()` | All receipts (auto-paginated) |
| `get_receipt(id)` | Full receipt: products, VAT, barcode |

### Products
| Method | Description |
|---|---|
| `search_products(term, sort_by, page)` | Search. Sort: `PRICE_ASC`, `PRICE_DESC`, or `None` |
| `search_with_suggestions(term)` | Autocomplete search |
| `get_product(code)` | Product by article code |
| `get_product_by_ean(ean)` | Product by EAN barcode |
| `get_products_by_codes(codes)` | Batch lookup |
| `get_related_products(code)` | Related products |

### Favorites
| Method | Description |
|---|---|
| `get_favorite_lists()` | All lists |
| `get_favorite_list_items(id)` | Products on a list |
| `rename_favorite_list(id, name, created_at)` | Rename |
| `update_favorite_list_items(id, products)` | Add/remove products |
| `delete_favorite_list(id)` | Delete |
| `share_favorite_list(id)` | Share → returns shared ID |

### Stores
| Method | Description |
|---|---|
| `search_stores(query)` | Search by location |
| `get_store(id)` | Store details |
| `get_place_suggestions(query)` | Place autocomplete |

### Content
| Method | Description |
|---|---|
| `get_weekdeals(week_offset=0)` | Weekly promotions |
| `get_leaflet_urls()` | Folder/leaflet PDF URLs |
| `get_category_menu()` | Full category tree |
| `get_new_products_page()` | New products |

### Loyalty Games
| Method | Description |
|---|---|
| `get_active_campaign(game_type)` | Active campaign |
| `get_tickets(game_type)` | Your tickets |
| `get_participate_question(game_type)` | Quiz question |

### Notifications
| Method | Description |
|---|---|
| `register_device(token)` | Register for push |
| `get_subscriptions(token)` | Current subscriptions |
| `subscribe(name, token)` | Subscribe to topic |
| `unsubscribe(name, token)` | Unsubscribe |

## Configuration

```python
client = ActionClient(
    locale="nl-NL",       # Country locale (default: nl-NL)
    timeout=30,           # Request timeout in seconds
    max_retries=3,        # Retries on rate limit (429)
    backoff_factor=2,     # Exponential backoff base
)
```

## Examples

See [`examples/`](examples/) — receipts, product search, stores, favorites, weekly deals.

## Technical Details

| | |
|---|---|
| **Endpoint** | `https://gateway.action.com/api/gateway` |
| **Protocol** | GraphQL (Apollo Server) |
| **Auth** | Email/password → JWT (access + refresh token) |
| **Rate limit** | ~10 req/s — auto-retry with exponential backoff |
| **Auto-refresh** | Transparently refreshes expired tokens on 401 |

## Disclaimer

This is an unofficial project. Not affiliated with Action. Use at your own risk.
