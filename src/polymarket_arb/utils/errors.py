"""Domain-specific exceptions."""


class PolymarketArbError(Exception):
    """Base exception."""


class APIError(PolymarketArbError):
    """API request failure."""

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        super().__init__(f"HTTP {status_code}: {message}")


class RateLimitError(APIError):
    """429 rate limit hit."""


class InsufficientLiquidityError(PolymarketArbError):
    """Order book too thin for requested size."""


class ConfigError(PolymarketArbError):
    """Missing or invalid configuration."""


class ApprovalRequired(PolymarketArbError):
    """Human approval gate not passed."""
