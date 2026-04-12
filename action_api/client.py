"""Core HTTP client with auth handling."""

import time
import warnings
import requests

from .exceptions import (
    ActionAPIError,
    ActionAuthError,
    ActionGraphQLError,
    ActionRateLimitError,
    ActionTransportError,
)

API_URL = "https://gateway.action.com/api/gateway"

DEFAULT_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
}

# All countries where Action operates
SUPPORTED_LOCALES = [
    "nl-NL", "de-DE", "fr-FR", "nl-BE", "fr-BE", "de-AT",
    "pl-PL", "es-ES", "it-IT", "pt-PT", "cs-CZ", "sk-SK",
    "hr-HR", "ro-RO", "de-CH", "fr-CH", "fr-LU",
]


class ActionClient:
    """Client for the Action store GraphQL API.

    Args:
        api_url: API endpoint. Defaults to production gateway.
        locale: Accept-Language locale. Defaults to nl-NL.
            See SUPPORTED_LOCALES for known values. Unknown locales
            emit a warning but are allowed.
        timeout: Request timeout in seconds. Defaults to 30.
        max_retries: Max retries on 429 rate limit. Defaults to 3.
        backoff_factor: Base for exponential backoff (seconds). Defaults to 2.

    Usage::

        client = ActionClient()
        client.login("user@example.com", "password")
        receipts = client.get_all_receipts()

    Supported locales:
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

    def __init__(self, api_url: str = API_URL, locale: str = "nl-NL",
                 timeout: float = 30, max_retries: int = 3,
                 backoff_factor: float = 2):
        if locale not in SUPPORTED_LOCALES:
            warnings.warn(
                f"Unknown locale '{locale}'. "
                f"Known locales: {', '.join(SUPPORTED_LOCALES)}",
                stacklevel=2,
            )
        self.api_url = api_url
        self.locale = locale
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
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
                 _is_retry: bool = False) -> dict:
        """Execute a GraphQL query/mutation and return the data dict."""
        headers = {}
        if authenticated and self._access_token:
            headers["Authorization"] = f"Bearer {self._access_token}"

        payload = {"query": query}
        if variables:
            payload["variables"] = variables
        if operation_name:
            payload["operationName"] = operation_name

        for attempt in range(self.max_retries):
            resp = self.session.post(
                self.api_url, json=payload, headers=headers,
                timeout=self.timeout,
            )

            if resp.status_code == 429:
                wait = self.backoff_factor ** (attempt + 1)
                time.sleep(wait)
                continue

            # Auto-refresh on 401 (once)
            if resp.status_code == 401 and authenticated and not _is_retry:
                if self._refresh_token:
                    try:
                        self.refresh_token()
                        return self._execute(
                            query, variables, operation_name,
                            authenticated=True, _is_retry=True,
                        )
                    except ActionAPIError:
                        pass
                raise ActionAuthError("Authentication failed (401)")

            if resp.status_code == 400:
                try:
                    result = resp.json()
                    if "errors" in result:
                        raise ActionGraphQLError(result["errors"], result.get("data"))
                except (ValueError, ActionGraphQLError):
                    raise

            if resp.status_code >= 400:
                raise ActionTransportError(resp.status_code)

            result = resp.json()
            if "errors" in result and not result.get("data"):
                raise ActionGraphQLError(result["errors"])
            return result.get("data", result)

        raise ActionRateLimitError(self.max_retries)

    def execute_raw(self, query: str, variables: dict | None = None,
                    operation_name: str | None = None) -> dict:
        """Execute an arbitrary GraphQL query. Used by the explorer."""
        return self._execute(query, variables, operation_name)

    # ─── Auth ────────────────────────────────────────────────────────────

    def login(self, email: str, password: str) -> dict:
        """Login and store tokens. Returns ``{"accessToken": ..., "refreshToken": ...}``."""
        from . import queries as q
        data = self._execute(
            q.LOGIN,
            {"input": {"email": email, "password": password}},
            "Login",
            authenticated=False,
        )
        login_data = data["login"]
        if login_data.get("error"):
            raise ActionAuthError(f"Login failed: {login_data['error']}")
        self._access_token = login_data["result"]["accessToken"]
        self._refresh_token = login_data["result"]["refreshToken"]
        return login_data["result"]

    def refresh_token(self) -> dict:
        """Refresh the access token. Requires a prior ``login()``."""
        if not self._refresh_token:
            raise ActionAuthError("No refresh token available. Call login() first.")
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
        """Send a password reset email."""
        from . import queries as q
        return self._execute(q.FORGOT_PASSWORD, {"email": email}, "ForgotPassword",
                             authenticated=False)

    def change_password(self, current: str, new: str) -> dict:
        """Change account password."""
        from . import queries as q
        return self._execute(q.CHANGE_PASSWORD,
                             {"currentPassword": current, "newPassword": new},
                             "ChangePassword")

    def delete_account(self) -> dict:
        """Delete the account. This is irreversible."""
        from . import queries as q
        return self._execute(q.DELETE_ACCOUNT, operation_name="DeleteAccount")

    # ─── Account ─────────────────────────────────────────────────────────

    def get_current_user(self) -> dict:
        """Get current user profile.

        Returns::

            {"id", "firstName", "lastName", "dateOfBirth", "email",
             "loyaltyCard": {"matrixCode"}, "personalisationConsent", "crmId"}
        """
        from . import queries as q
        data = self._execute(q.GET_CURRENT_USER, operation_name="GetCurrentUser")
        return data["currentUser"]

    def update_user_data(self, first_name: str, last_name: str, dob: str) -> dict:
        """Update name and date of birth."""
        from . import queries as q
        return self._execute(q.UPDATE_USER_DATA,
                             {"firstName": first_name, "lastName": last_name, "dob": dob},
                             "UpdateUserData")["updateUserData"]

    def get_preferences(self) -> dict:
        """Get newsletter/marketing preferences."""
        from . import queries as q
        data = self._execute(q.GET_FULL_ACCOUNT_PREFERENCES,
                             operation_name="FullAccountPreferences")
        return data["fullAccountPreferences"]

    def update_preferences(self, **kwargs) -> dict:
        """Update newsletter/marketing preferences."""
        from . import queries as q
        return self._execute(q.UPDATE_FULL_ACCOUNT_PREFERENCES, kwargs,
                             "UpdateFullAccountPreferencesV2")

    def get_customer_interests(self) -> dict:
        """Get personal interests and living preferences."""
        from . import queries as q
        data = self._execute(q.GET_CUSTOMER_INTERESTS,
                             operation_name="GetCustomerInterests")
        return data["customerInterests"]

    def save_customer_interests(self, items: list) -> dict:
        """Update personal interests."""
        from . import queries as q
        return self._execute(q.SAVE_CUSTOMER_INTERESTS, {"items": items},
                             "SaveCustomerInterests")

    # ─── Receipts ────────────────────────────────────────────────────────

    def get_receipts(self, offset: str | None = None) -> dict:
        """Get one page of receipts.

        Returns::

            {"receipts": [...], "offset": "..." or None}
        """
        from . import queries as q
        variables = {}
        if offset:
            variables["offset"] = offset
        data = self._execute(q.GET_RECEIPTS, variables, "GetReceipts")
        return data["receiptList"]

    def get_all_receipts(self, max_pages: int = 100) -> list[dict]:
        """Fetch all receipts with automatic pagination.

        Args:
            max_pages: Safety limit to prevent infinite loops. Defaults to 100.
        """
        all_receipts = []
        offset = None
        for _ in range(max_pages):
            page = self.get_receipts(offset)
            receipts = page.get("receipts", [])
            all_receipts.extend(receipts)
            new_offset = page.get("offset")
            if not receipts or not new_offset or new_offset == offset:
                break
            offset = new_offset
            time.sleep(1)
        return all_receipts

    def get_receipt(self, receipt_id: str) -> dict:
        """Get full receipt details including products and VAT breakdown."""
        from . import queries as q
        data = self._execute(q.GET_SINGLE_RECEIPT, {"receiptId": receipt_id},
                             "GetSingleReceipt")
        return data["receipt"]

    # ─── Products ────────────────────────────────────────────────────────

    def search_products(self, search_term: str = "*",
                        sort_by: str | None = None,
                        page: int = 0) -> dict:
        """Search products.

        Args:
            search_term: Search query. Use ``"*"`` for all products.
            sort_by: Sort order — ``"PRICE_ASC"``, ``"PRICE_DESC"``, or None for relevance.
            page: Zero-based page number for pagination.

        Returns::

            {"products": [...], "pagination": {"numberOfPages", "numberOfResults"}}
        """
        from . import queries as q
        input_vars: dict = {"searchTerm": search_term}
        if sort_by:
            input_vars["sortBy"] = sort_by
        if page:
            input_vars["page"] = page
        data = self._execute(q.PRODUCT_SEARCH, {"input": input_vars}, "ProductSearch")
        result = data["searchProducts"]["productResults"]
        return {
            "products": [sp["product"] for sp in result.get("searchProducts", [])],
            "pagination": result.get("pagination", {}),
        }

    def search_with_suggestions(self, search_term: str) -> dict:
        """Search with autocomplete suggestions."""
        from . import queries as q
        data = self._execute(q.PRODUCT_SEARCH_WITH_SUGGESTIONS,
                             {"input": {"searchTerm": search_term}},
                             "ProductSearchWithSuggestions")
        result = data["searchWithSuggestions"]["productResults"]
        return {
            "products": [sp["product"] for sp in result.get("searchProducts", [])],
        }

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

    def get_related_products(self, product_code: str) -> list[dict]:
        """Get related products for a product code."""
        from . import queries as q
        data = self._execute(q.RELATED_PRODUCTS_SEARCH,
                             {"input": {"productCode": product_code}},
                             "RelatedProductsSearch")
        result = data["searchRelatedProducts"]["productResults"]
        return [sp["product"] for sp in result.get("searchProducts", [])]

    # ─── Favorites ───────────────────────────────────────────────────────

    def get_favorite_lists(self) -> dict:
        """Get all favorite lists.

        Returns::

            {"maxProductsPerList": int, "lists": [...]}
        """
        from . import queries as q
        data = self._execute(q.GET_FAVORITE_LISTS, operation_name="GetFavoriteLists")
        return data["favoritesGetListsV2"]

    def get_favorite_list_items(self, list_id: str) -> list[dict]:
        """Get products on a favorite list."""
        from . import queries as q
        data = self._execute(q.GET_ITEMS_ON_FAVORITE_LIST, {"listId": list_id},
                             "GetItemsOnFavoriteList")
        return data["favoritesGetList"]["items"]

    def rename_favorite_list(self, list_id: str, name: str,
                             created_at: str) -> dict:
        """Rename a favorite list."""
        from . import queries as q
        return self._execute(q.CHANGE_FAVORITE_LIST,
                             {"listId": list_id, "name": name,
                              "createdAt": created_at},
                             "ChangeFavoriteList")["favoritesChangeList"]

    def update_favorite_list_items(self, list_id: str, products: list) -> dict:
        """Add/remove products on a favorite list."""
        from . import queries as q
        return self._execute(q.CHANGE_ITEMS_FOR_FAVORITE_LIST,
                             {"listId": list_id, "products": products},
                             "ChangeItemsForFavoriteList")["favoritesChangeListItems"]

    def delete_favorite_list(self, list_id: str) -> dict:
        """Delete a favorite list."""
        from . import queries as q
        return self._execute(q.DELETE_FAVORITE_LIST, {"listId": list_id},
                             "DeleteFavoriteList")["favoritesDeleteList"]

    def share_favorite_list(self, list_id: str) -> str:
        """Share a favorite list. Returns the shared list ID."""
        from . import queries as q
        data = self._execute(q.SHARE_FAVORITE_LIST, {"listId": list_id},
                             "ShareFavoriteList")
        return data["shareFavoriteList"]["sharedFavoriteListId"]

    # ─── Stores ──────────────────────────────────────────────────────────

    def search_stores(self, query: str | None = None) -> list[dict]:
        """Search stores by location. Returns list of store dicts."""
        from . import queries as q
        variables = {}
        if query:
            variables["input"] = {"query": query}
        data = self._execute(q.GET_STORES, variables, "GetStores")
        return data["storeSearchV2"]

    def get_store(self, store_id: str) -> dict:
        """Get store details by ID."""
        from . import queries as q
        data = self._execute(q.GET_STORE_DETAILS, {"id": store_id},
                             "GetStoreDetails")
        return data["storeDetails"]

    def get_place_suggestions(self, query: str) -> list[dict]:
        """Autocomplete place search. Returns list of suggestions."""
        from . import queries as q
        data = self._execute(q.GET_PLACE_SUGGESTIONS, {"query": query},
                             "GetPlaceSuggestions")
        return data["getPlaceSuggestions"]

    # ─── Content ─────────────────────────────────────────────────────────

    def get_weekdeals(self, week_offset: int = 0) -> dict:
        """Get weekly deals. Use week_offset=1 for next week."""
        from . import queries as q
        data = self._execute(q.GET_WEEKDEALS, {"weekOffset": week_offset},
                             "GetWeekdeals")
        return data["weekdeals"]

    def get_leaflet_urls(self) -> dict:
        """Get leaflet/folder PDF URLs.

        Returns::

            {"weekdeals": "https://...", "nextWeekdeals": "...", "presents": "..."}
        """
        from . import queries as q
        data = self._execute(q.GET_LEAFLET_URLS, operation_name="GetCmsLeafletUrls")
        return data["cmsLeafletUrls"]

    def get_category_menu(self) -> dict:
        """Get full product category tree."""
        from . import queries as q
        data = self._execute(q.GET_CATEGORY_MENU, operation_name="GetCategoryMenu")
        return data["categoryMenu"]

    def get_new_products_page(self) -> dict:
        """Get new products page content."""
        from . import queries as q
        return self._execute(q.GET_NEW_PRODUCTS_PAGE,
                             operation_name="GetNewProductsPage")

    # ─── Loyalty Games ───────────────────────────────────────────────────

    def get_active_campaign(self, game_type: str) -> dict:
        """Get active loyalty game campaign."""
        from . import queries as q
        data = self._execute(q.GET_ACTIVE_LOYALTY_CAMPAIGN,
                             {"gameType": game_type},
                             "GetActiveLoyaltyGameCampaign")
        return data["loyaltyGamesActiveCampaign"]

    def get_tickets(self, game_type: str) -> list[dict]:
        """Get your game tickets."""
        from . import queries as q
        data = self._execute(q.GET_TICKETS, {"gameType": game_type}, "GetTickets")
        return data["loyaltyGamesTickets"]["tickets"]

    def get_participate_question(self, game_type: str) -> dict:
        """Get quiz/participation question."""
        from . import queries as q
        data = self._execute(q.GET_PARTICIPATE_QUESTION,
                             {"gameType": game_type},
                             "GetLoyaltyGamesParticipateQuestion")
        return data["loyaltyGamesParticipateQuestion"]

    # ─── Notifications ───────────────────────────────────────────────────

    def register_device(self, device_token: str) -> dict:
        """Register device for push notifications."""
        from . import queries as q
        return self._execute(q.REGISTER_DEVICE, {"deviceToken": device_token},
                             "RegisterDevice")

    def get_subscriptions(self, device_token: str) -> list[dict]:
        """Get current notification subscriptions."""
        from . import queries as q
        data = self._execute(q.GET_SUBSCRIPTIONS, {"deviceToken": device_token},
                             "GetSubscriptions")
        return data["notificationsSubscriptions"]["subscriptions"]

    def subscribe(self, name: str, device_token: str) -> dict:
        """Subscribe to a notification topic."""
        from . import queries as q
        return self._execute(q.SUBSCRIBE,
                             {"name": name, "deviceToken": device_token},
                             "Subscribe")

    def unsubscribe(self, name: str, device_token: str) -> dict:
        """Unsubscribe from a notification topic."""
        from . import queries as q
        return self._execute(q.UNSUBSCRIBE,
                             {"name": name, "deviceToken": device_token},
                             "Unsubscribe")
