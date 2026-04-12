"""Tests for ActionClient and exception hierarchy."""

import warnings
import pytest
from unittest.mock import patch, MagicMock
from action_api import (
    ActionClient,
    ActionAPIError,
    ActionAuthError,
    ActionGraphQLError,
    ActionRateLimitError,
    ActionTransportError,
)


# ── Exception hierarchy ──────────────────────────────────────────────────────


class TestExceptionHierarchy:
    def test_all_inherit_from_base(self):
        assert issubclass(ActionGraphQLError, ActionAPIError)
        assert issubclass(ActionAuthError, ActionAPIError)
        assert issubclass(ActionRateLimitError, ActionAPIError)
        assert issubclass(ActionTransportError, ActionAPIError)

    def test_graphql_error_message(self):
        err = ActionGraphQLError(
            [{"message": "Field not found"}, {"message": "Bad input"}]
        )
        assert "Field not found" in str(err)
        assert "Bad input" in str(err)
        assert len(err.errors) == 2

    def test_auth_error_defaults(self):
        err = ActionAuthError()
        assert err.status_code == 401
        assert "Authentication failed" in str(err)

    def test_rate_limit_error(self):
        err = ActionRateLimitError(3)
        assert err.status_code == 429
        assert "3 retries" in str(err)

    def test_transport_error(self):
        err = ActionTransportError(500)
        assert err.status_code == 500
        assert "500" in str(err)

    def test_graphql_error_preserves_data(self):
        err = ActionGraphQLError(
            [{"message": "partial"}],
            data={"user": {"name": "test"}},
        )
        assert err.data == {"user": {"name": "test"}}


# ── Client initialization ────────────────────────────────────────────────────


class TestClientInit:
    def test_default_locale(self):
        c = ActionClient()
        assert c.locale == "nl-NL"
        assert c.session.headers["Accept-Language"] == "nl-NL"

    def test_custom_locale(self):
        c = ActionClient(locale="de-DE")
        assert c.locale == "de-DE"
        assert c.session.headers["Accept-Language"] == "de-DE"

    def test_unknown_locale_warns(self):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            c = ActionClient(locale="xx-XX")
            assert len(w) == 1
            assert "Unknown locale" in str(w[0].message)
            assert c.locale == "xx-XX"

    def test_default_timeout(self):
        c = ActionClient()
        assert c.timeout == 30

    def test_custom_timeout(self):
        c = ActionClient(timeout=10, max_retries=5, backoff_factor=1.5)
        assert c.timeout == 10
        assert c.max_retries == 5
        assert c.backoff_factor == 1.5

    def test_no_tokens_initially(self):
        c = ActionClient()
        assert c._access_token is None
        assert c._refresh_token is None


# ── Auth guards ──────────────────────────────────────────────────────────────


class TestAuthGuards:
    def test_refresh_without_login_raises(self):
        c = ActionClient()
        with pytest.raises(ActionAuthError, match="login"):
            c.refresh_token()


# ── HTTP execution ───────────────────────────────────────────────────────────


class TestExecute:
    def _mock_response(self, status_code=200, json_data=None):
        resp = MagicMock()
        resp.status_code = status_code
        resp.json.return_value = json_data or {}
        resp.raise_for_status = MagicMock()
        if status_code >= 400:
            from requests.exceptions import HTTPError

            resp.raise_for_status.side_effect = HTTPError(response=resp)
        return resp

    @patch("action_api.client.requests.Session")
    def test_successful_query(self, MockSession):
        session = MockSession.return_value
        session.headers = {}
        session.post.return_value = self._mock_response(
            200, {"data": {"currentUser": {"name": "Test"}}}
        )
        c = ActionClient()
        result = c._execute("query { currentUser { name } }")
        assert result == {"currentUser": {"name": "Test"}}

    @patch("action_api.client.requests.Session")
    def test_graphql_errors_raise(self, MockSession):
        session = MockSession.return_value
        session.headers = {}
        session.post.return_value = self._mock_response(
            200, {"errors": [{"message": "Not found"}]}
        )
        c = ActionClient()
        with pytest.raises(ActionGraphQLError, match="Not found"):
            c._execute("query { bad }")

    @patch("action_api.client.requests.Session")
    def test_401_raises_auth_error(self, MockSession):
        session = MockSession.return_value
        session.headers = {}
        session.post.return_value = self._mock_response(401)
        c = ActionClient()
        with pytest.raises(ActionAuthError):
            c._execute("query { user }", authenticated=True)

    @patch("action_api.client.requests.Session")
    def test_429_retries_and_raises(self, MockSession):
        session = MockSession.return_value
        session.headers = {}
        session.post.return_value = self._mock_response(429)
        c = ActionClient(max_retries=2, backoff_factor=0.01)
        with pytest.raises(ActionRateLimitError, match="2 retries"):
            c._execute("query { x }")
        assert session.post.call_count == 2

    @patch("action_api.client.requests.Session")
    def test_500_raises_transport_error(self, MockSession):
        session = MockSession.return_value
        session.headers = {}
        session.post.return_value = self._mock_response(500)
        c = ActionClient()
        with pytest.raises(ActionTransportError):
            c._execute("query { x }")

    @patch("action_api.client.requests.Session")
    def test_400_with_graphql_errors(self, MockSession):
        session = MockSession.return_value
        session.headers = {}
        session.post.return_value = self._mock_response(
            400, {"errors": [{"message": "Validation failed"}]}
        )
        c = ActionClient()
        with pytest.raises(ActionGraphQLError, match="Validation failed"):
            c._execute("query { bad }")

    @patch("action_api.client.requests.Session")
    def test_auth_header_sent_when_logged_in(self, MockSession):
        session = MockSession.return_value
        session.headers = {}
        session.post.return_value = self._mock_response(200, {"data": {"ok": True}})
        c = ActionClient()
        c._access_token = "test-token"
        c._execute("query { ok }")
        call_kwargs = session.post.call_args
        assert call_kwargs.kwargs["headers"]["Authorization"] == "Bearer test-token"

    @patch("action_api.client.requests.Session")
    def test_timeout_passed_to_post(self, MockSession):
        session = MockSession.return_value
        session.headers = {}
        session.post.return_value = self._mock_response(200, {"data": {}})
        c = ActionClient(timeout=42)
        c._execute("query { x }")
        call_kwargs = session.post.call_args
        assert call_kwargs.kwargs["timeout"] == 42


# ── Return type consistency ──────────────────────────────────────────────────


class TestReturnTypes:
    """Verify all methods unwrap GraphQL root keys consistently."""

    def _client_with_mock(self, response_data):
        c = ActionClient()
        c._access_token = "test"
        c._execute = MagicMock(return_value=response_data)
        return c

    def test_get_current_user_unwraps(self):
        c = self._client_with_mock({"currentUser": {"firstName": "Test"}})
        result = c.get_current_user()
        assert result == {"firstName": "Test"}

    def test_get_receipts_unwraps(self):
        c = self._client_with_mock({"receiptList": {"receipts": [], "offset": None}})
        result = c.get_receipts()
        assert "receipts" in result
        assert "offset" in result

    def test_get_receipt_unwraps(self):
        c = self._client_with_mock({"receipt": {"receiptNumber": "123"}})
        result = c.get_receipt("id")
        assert result == {"receiptNumber": "123"}

    def test_search_products_returns_flat(self):
        c = self._client_with_mock(
            {
                "searchProducts": {
                    "productResults": {
                        "searchProducts": [{"product": {"code": "1"}}],
                        "pagination": {"numberOfResults": 1},
                    }
                }
            }
        )
        result = c.search_products("test")
        assert "products" in result
        assert "pagination" in result
        assert result["products"] == [{"code": "1"}]

    def test_search_stores_returns_list(self):
        c = self._client_with_mock({"storeSearchV2": [{"id": "1", "name": "Test"}]})
        result = c.search_stores("Test")
        assert isinstance(result, list)
        assert result[0]["name"] == "Test"

    def test_get_store_unwraps(self):
        c = self._client_with_mock({"storeDetails": {"id": "1"}})
        result = c.get_store("1")
        assert result == {"id": "1"}

    def test_get_favorite_lists_unwraps(self):
        c = self._client_with_mock(
            {"favoritesGetListsV2": {"lists": [], "maxProductsPerList": 50}}
        )
        result = c.get_favorite_lists()
        assert "lists" in result
        assert "maxProductsPerList" in result

    def test_get_favorite_list_items_unwraps(self):
        c = self._client_with_mock({"favoritesGetList": {"items": [{"amount": 1}]}})
        result = c.get_favorite_list_items("id")
        assert isinstance(result, list)

    def test_share_favorite_list_returns_id(self):
        c = self._client_with_mock(
            {"shareFavoriteList": {"sharedFavoriteListId": "abc"}}
        )
        result = c.share_favorite_list("id")
        assert result == "abc"

    def test_get_leaflet_urls_unwraps(self):
        c = self._client_with_mock({"cmsLeafletUrls": {"weekdeals": "https://..."}})
        result = c.get_leaflet_urls()
        assert result == {"weekdeals": "https://..."}

    def test_get_weekdeals_unwraps(self):
        c = self._client_with_mock({"weekdeals": {"promotion": {"label": "test"}}})
        result = c.get_weekdeals()
        assert result["promotion"]["label"] == "test"

    def test_get_category_menu_unwraps(self):
        c = self._client_with_mock({"categoryMenu": {"categories": []}})
        result = c.get_category_menu()
        assert "categories" in result

    def test_get_preferences_unwraps(self):
        c = self._client_with_mock(
            {"fullAccountPreferences": {"promoNewsletterOptIn": True}}
        )
        result = c.get_preferences()
        assert result == {"promoNewsletterOptIn": True}

    def test_get_customer_interests_unwraps(self):
        c = self._client_with_mock({"customerInterests": {"interests": []}})
        result = c.get_customer_interests()
        assert result == {"interests": []}


# ── Pagination ───────────────────────────────────────────────────────────────


class TestPagination:
    def test_get_all_receipts_paginates(self):
        c = ActionClient()
        c._access_token = "test"
        pages = [
            {"receipts": [{"id": "1"}, {"id": "2"}], "offset": "cursor1"},
            {"receipts": [{"id": "3"}], "offset": None},
        ]
        call_count = [0]

        def mock_get(offset=None):
            result = pages[call_count[0]]
            call_count[0] += 1
            return result

        c.get_receipts = mock_get
        result = c.get_all_receipts()
        assert len(result) == 3
        assert [r["id"] for r in result] == ["1", "2", "3"]

    def test_get_all_receipts_respects_max_pages(self):
        c = ActionClient()
        c._access_token = "test"
        call_count = [0]

        def mock_get(offset=None):
            call_count[0] += 1
            return {
                "receipts": [{"id": str(call_count[0])}],
                "offset": f"cursor{call_count[0]}",
            }

        c.get_receipts = mock_get
        result = c.get_all_receipts(max_pages=3)
        assert len(result) == 3
        assert call_count[0] == 3

    def test_search_products_page_param(self):
        c = ActionClient()
        c._access_token = "test"
        c._execute = MagicMock(
            return_value={
                "searchProducts": {
                    "productResults": {
                        "searchProducts": [],
                        "pagination": {"numberOfResults": 0, "numberOfPages": 0},
                    }
                }
            }
        )
        c.search_products("test", page=2)
        call_args = c._execute.call_args
        assert call_args.args[1]["input"]["page"] == 2
