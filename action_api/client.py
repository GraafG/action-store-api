"""Core HTTP client with auth handling."""

import time
import requests

API_URL = "https://gateway.action.com/api/gateway"

DEFAULT_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Accept-Language": "nl-NL",
}


class ActionAPIError(Exception):
    """Raised when the API returns GraphQL errors."""

    def __init__(self, errors, data=None):
        self.errors = errors
        self.data = data
        messages = [e.get("message", "Unknown error") for e in errors]
        super().__init__("; ".join(messages))


class ActionClient:
    """Client for the Action store GraphQL API.

    Usage:
        client = ActionClient()
        client.login("user@example.com", "password")
        receipts = client.get_receipts()

    Supported locales (set via `locale` parameter):
        nl-NL  Netherlands        de-DE  Germany
        fr-FR  France             nl-BE  Belgium (Dutch)
        fr-BE  Belgium (French)   de-AT  Austria
        pl-PL  Poland             es-ES  Spain
        it-IT  Italy              pt-PT  Portugal
        cs-CZ  Czech Republic     sk-SK  Slovakia
        hr-HR  Croatia            ro-RO  Romania
        de-CH  Switzerland (DE)   fr-CH  Switzerland (FR)
        fr-LU  Luxembourg
    """

    # All countries where Action operates
    SUPPORTED_LOCALES = [
        "nl-NL", "de-DE", "fr-FR", "nl-BE", "fr-BE", "de-AT",
        "pl-PL", "es-ES", "it-IT", "pt-PT", "cs-CZ", "sk-SK",
        "hr-HR", "ro-RO", "de-CH", "fr-CH", "fr-LU",
    ]

    def __init__(self, api_url: str = API_URL, locale: str = "nl-NL"):
        if locale not in self.SUPPORTED_LOCALES:
            raise ValueError(
                f"Unsupported locale '{locale}'. "
                f"Supported: {', '.join(self.SUPPORTED_LOCALES)}"
            )
        self.api_url = api_url
        self.locale = locale
        self.session = requests.Session()
        self.session.headers.update({
            **DEFAULT_HEADERS,
            "Accept-Language": locale,
        })
        self._access_token: str | None = None
        self._refresh_token: str | None = None

    # ─── Low-level ───────────────────────────────────────────────────────

    def _execute(self, query: str, variables: dict | None = None,
                 operation_name: str | None = None,
                 authenticated: bool = True,
                 retries: int = 3) -> dict:
        """Execute a GraphQL query/mutation and return the data dict."""
        headers = {}
        if authenticated and self._access_token:
            headers["Authorization"] = f"Bearer {self._access_token}"

        payload = {"query": query}
        if variables:
            payload["variables"] = variables
        if operation_name:
            payload["operationName"] = operation_name

        last_resp = None
        for attempt in range(retries):
            resp = self.session.post(self.api_url, json=payload, headers=headers)
            last_resp = resp
            if resp.status_code == 429:
                wait = 2 ** (attempt + 1)
                time.sleep(wait)
                continue
            if resp.status_code == 400:
                try:
                    result = resp.json()
                    if "errors" in result:
                        raise ActionAPIError(result["errors"], result.get("data"))
                except (ValueError, ActionAPIError):
                    raise
                except Exception:
                    pass
            resp.raise_for_status()
            result = resp.json()
            if "errors" in result and not result.get("data"):
                raise ActionAPIError(result["errors"])
            return result.get("data", result)

        # All retries exhausted (rate limited)
        raise ActionAPIError([{
            "message": f"Rate limited after {retries} retries",
            "extensions": {"code": "RATE_LIMITED"},
        }])

    def execute_raw(self, query: str, variables: dict | None = None,
                    operation_name: str | None = None) -> dict:
        """Execute an arbitrary GraphQL query. Used by the explorer."""
        return self._execute(query, variables, operation_name)

    # ─── Auth ────────────────────────────────────────────────────────────

    def login(self, email: str, password: str) -> dict:
        """Login and store tokens. Returns user tokens."""
        from . import queries as q
        data = self._execute(
            q.LOGIN,
            {"input": {"email": email, "password": password}},
            "Login",
            authenticated=False,
        )
        login_data = data["login"]
        if login_data.get("error"):
            raise ActionAPIError([{"message": f"Login failed: {login_data['error']}"}])
        self._access_token = login_data["result"]["accessToken"]
        self._refresh_token = login_data["result"]["refreshToken"]
        return login_data["result"]

    def refresh_token(self) -> dict:
        """Refresh the access token. Requires a prior login()."""
        if not self._refresh_token:
            raise ValueError("No refresh token available. Call login() first.")
        from . import queries as q
        data = self._execute(
            q.REFRESH_TOKEN,
            {"input": {"refreshToken": self._refresh_token}},
            "RefreshToken",
            authenticated=False,
        )
        self._access_token = data["refreshToken"]["accessToken"]
        self._refresh_token = data["refreshToken"]["refreshToken"]
        return data["refreshToken"]

    def forgot_password(self, email: str):
        from . import queries as q
        return self._execute(q.FORGOT_PASSWORD, {"email": email}, "ForgotPassword",
                             authenticated=False)

    def change_password(self, current: str, new: str) -> dict:
        from . import queries as q
        return self._execute(q.CHANGE_PASSWORD,
                             {"currentPassword": current, "newPassword": new},
                             "ChangePassword")

    def delete_account(self) -> dict:
        from . import queries as q
        return self._execute(q.DELETE_ACCOUNT, operation_name="DeleteAccount")

    # ─── Account ─────────────────────────────────────────────────────────

    def get_current_user(self) -> dict:
        from . import queries as q
        return self._execute(q.GET_CURRENT_USER, operation_name="GetCurrentUser")

    def update_user_data(self, first_name: str, last_name: str, dob: str) -> dict:
        from . import queries as q
        return self._execute(q.UPDATE_USER_DATA,
                             {"firstName": first_name, "lastName": last_name, "dob": dob},
                             "UpdateUserData")

    def get_preferences(self) -> dict:
        from . import queries as q
        return self._execute(q.GET_FULL_ACCOUNT_PREFERENCES,
                             operation_name="FullAccountPreferences")

    def update_preferences(self, **kwargs) -> dict:
        from . import queries as q
        return self._execute(q.UPDATE_FULL_ACCOUNT_PREFERENCES, kwargs,
                             "UpdateFullAccountPreferencesV2")

    def get_customer_interests(self) -> dict:
        from . import queries as q
        return self._execute(q.GET_CUSTOMER_INTERESTS,
                             operation_name="GetCustomerInterests")

    def save_customer_interests(self, items: list) -> dict:
        from . import queries as q
        return self._execute(q.SAVE_CUSTOMER_INTERESTS, {"items": items},
                             "SaveCustomerInterests")

    # ─── Receipts ────────────────────────────────────────────────────────

    def get_receipts(self, offset: str | None = None) -> dict:
        """Get one page of receipts."""
        from . import queries as q
        variables = {}
        if offset:
            variables["offset"] = offset
        return self._execute(q.GET_RECEIPTS, variables, "GetReceipts")

    def get_all_receipts(self) -> list[dict]:
        """Fetch all receipts with automatic pagination."""
        all_receipts = []
        offset = None
        while True:
            data = self.get_receipts(offset)
            rl = data["receiptList"]
            receipts = rl.get("receipts", [])
            all_receipts.extend(receipts)
            new_offset = rl.get("offset")
            if not receipts or not new_offset or new_offset == offset:
                break
            offset = new_offset
            time.sleep(1)
        return all_receipts

    def get_receipt(self, receipt_id: str) -> dict:
        """Get full receipt details."""
        from . import queries as q
        data = self._execute(q.GET_SINGLE_RECEIPT, {"receiptId": receipt_id},
                             "GetSingleReceipt")
        return data["receipt"]

    # ─── Products ────────────────────────────────────────────────────────

    def search_products(self, search_term: str = "*",
                        sort_by: str | None = None) -> dict:
        """Search products. sort_by: PRICE_ASC, PRICE_DESC, or None for relevance."""
        from . import queries as q
        input_vars = {"searchTerm": search_term}
        if sort_by:
            input_vars["sortBy"] = sort_by
        return self._execute(q.PRODUCT_SEARCH,
                             {"input": input_vars},
                             "ProductSearch")

    def search_with_suggestions(self, search_term: str) -> dict:
        from . import queries as q
        return self._execute(q.PRODUCT_SEARCH_WITH_SUGGESTIONS,
                             {"input": {"searchTerm": search_term}},
                             "ProductSearchWithSuggestions")

    def get_product(self, code: str) -> dict:
        """Get product details by article code."""
        from . import queries as q
        data = self._execute(q.GET_PRODUCT_BY_CODE, {"code": code},
                             "GetProductDetailsByCode")
        return data["product"]

    def get_product_by_ean(self, ean: str) -> dict:
        """Lookup product by EAN barcode."""
        from . import queries as q
        data = self._execute(q.GET_PRODUCT_BY_EAN, {"ean": ean},
                             "GetProductCodeFromEan")
        return data["productByEan"]

    def get_products_by_codes(self, codes: list[str]) -> list[dict]:
        """Batch lookup products by codes."""
        from . import queries as q
        data = self._execute(q.GET_PRODUCTS_BY_CODES, {"codes": codes},
                             "GetProductsByCodes")
        return data["products"]

    def get_related_products(self, product_code: str) -> dict:
        from . import queries as q
        return self._execute(q.RELATED_PRODUCTS_SEARCH,
                             {"input": {"productCode": product_code}},
                             "RelatedProductsSearch")

    # ─── Favorites ───────────────────────────────────────────────────────

    def get_favorite_lists(self) -> dict:
        from . import queries as q
        return self._execute(q.GET_FAVORITE_LISTS,
                             operation_name="GetFavoriteLists")

    def get_favorite_list_items(self, list_id: str) -> dict:
        from . import queries as q
        return self._execute(q.GET_ITEMS_ON_FAVORITE_LIST, {"listId": list_id},
                             "GetItemsOnFavoriteList")

    def rename_favorite_list(self, list_id: str, name: str,
                             created_at: str) -> dict:
        from . import queries as q
        return self._execute(q.CHANGE_FAVORITE_LIST,
                             {"listId": list_id, "name": name,
                              "createdAt": created_at},
                             "ChangeFavoriteList")

    def update_favorite_list_items(self, list_id: str, products: list) -> dict:
        from . import queries as q
        return self._execute(q.CHANGE_ITEMS_FOR_FAVORITE_LIST,
                             {"listId": list_id, "products": products},
                             "ChangeItemsForFavoriteList")

    def delete_favorite_list(self, list_id: str) -> dict:
        from . import queries as q
        return self._execute(q.DELETE_FAVORITE_LIST, {"listId": list_id},
                             "DeleteFavoriteList")

    def share_favorite_list(self, list_id: str) -> dict:
        from . import queries as q
        return self._execute(q.SHARE_FAVORITE_LIST, {"listId": list_id},
                             "ShareFavoriteList")

    # ─── Stores ──────────────────────────────────────────────────────────

    def search_stores(self, query: str | None = None) -> dict:
        from . import queries as q
        variables = {}
        if query:
            variables["input"] = {"query": query}
        return self._execute(q.GET_STORES, variables, "GetStores")

    def get_store(self, store_id: str) -> dict:
        from . import queries as q
        return self._execute(q.GET_STORE_DETAILS, {"id": store_id},
                             "GetStoreDetails")

    def get_place_suggestions(self, query: str) -> dict:
        from . import queries as q
        return self._execute(q.GET_PLACE_SUGGESTIONS, {"query": query},
                             "GetPlaceSuggestions")

    # ─── Content ─────────────────────────────────────────────────────────

    def get_weekdeals(self, week_offset: int = 0) -> dict:
        from . import queries as q
        return self._execute(q.GET_WEEKDEALS, {"weekOffset": week_offset},
                             "GetWeekdeals")

    def get_leaflet_urls(self) -> dict:
        from . import queries as q
        return self._execute(q.GET_LEAFLET_URLS, operation_name="GetCmsLeafletUrls")

    def get_category_menu(self) -> dict:
        from . import queries as q
        return self._execute(q.GET_CATEGORY_MENU, operation_name="GetCategoryMenu")

    def get_new_products_page(self) -> dict:
        from . import queries as q
        return self._execute(q.GET_NEW_PRODUCTS_PAGE,
                             operation_name="GetNewProductsPage")

    # ─── Loyalty Games ───────────────────────────────────────────────────

    def get_active_campaign(self, game_type: str) -> dict:
        from . import queries as q
        return self._execute(q.GET_ACTIVE_LOYALTY_CAMPAIGN,
                             {"gameType": game_type},
                             "GetActiveLoyaltyGameCampaign")

    def get_tickets(self, game_type: str) -> dict:
        from . import queries as q
        return self._execute(q.GET_TICKETS, {"gameType": game_type}, "GetTickets")

    def get_participate_question(self, game_type: str) -> dict:
        from . import queries as q
        return self._execute(q.GET_PARTICIPATE_QUESTION,
                             {"gameType": game_type},
                             "GetLoyaltyGamesParticipateQuestion")

    # ─── Notifications ───────────────────────────────────────────────────

    def register_device(self, device_token: str) -> dict:
        from . import queries as q
        return self._execute(q.REGISTER_DEVICE, {"deviceToken": device_token},
                             "RegisterDevice")

    def get_subscriptions(self, device_token: str) -> dict:
        from . import queries as q
        return self._execute(q.GET_SUBSCRIPTIONS, {"deviceToken": device_token},
                             "GetSubscriptions")

    def subscribe(self, name: str, device_token: str) -> dict:
        from . import queries as q
        return self._execute(q.SUBSCRIBE,
                             {"name": name, "deviceToken": device_token},
                             "Subscribe")

    def unsubscribe(self, name: str, device_token: str) -> dict:
        from . import queries as q
        return self._execute(q.UNSUBSCRIBE,
                             {"name": name, "deviceToken": device_token},
                             "Unsubscribe")
