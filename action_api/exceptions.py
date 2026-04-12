"""Exception types for the Action API client."""


class ActionAPIError(Exception):
    """Base error for all Action API failures."""

    def __init__(
        self,
        message: str,
        *,
        errors: list | None = None,
        data: dict | None = None,
        status_code: int | None = None,
    ):
        self.errors = errors or []
        self.data = data
        self.status_code = status_code
        super().__init__(message)


class ActionGraphQLError(ActionAPIError):
    """The API returned GraphQL-level errors."""

    def __init__(self, errors: list, data: dict | None = None):
        messages = [e.get("message", "Unknown error") for e in errors]
        super().__init__(
            "; ".join(messages),
            errors=errors,
            data=data,
        )


class ActionAuthError(ActionAPIError):
    """Authentication or authorization failure."""

    def __init__(
        self, message: str = "Authentication failed", errors: list | None = None
    ):
        super().__init__(message, errors=errors or [], status_code=401)


class ActionRateLimitError(ActionAPIError):
    """Rate limited by the API."""

    def __init__(self, retries: int):
        super().__init__(
            f"Rate limited after {retries} retries",
            status_code=429,
        )


class ActionTransportError(ActionAPIError):
    """HTTP transport failure (non-GraphQL)."""

    def __init__(self, status_code: int, message: str | None = None):
        super().__init__(
            message or f"HTTP {status_code} error",
            status_code=status_code,
        )
