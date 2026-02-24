"""Domain-level exceptions.

These exceptions are intentionally framework-agnostic (no FastAPI/HTTP
coupling) so adapters, use-cases, and routes can map them appropriately.
"""

from __future__ import annotations


class DomainError(Exception):
    """Base class for domain/application errors."""


class MarketDataError(DomainError):
    """Base error for market data retrieval failures."""


class MarketDataUnavailableError(MarketDataError):
    """Upstream market data provider is unavailable."""


class MarketDataTimeoutError(MarketDataError):
    """Upstream market data provider timed out."""


class MarketDataRateLimitError(MarketDataError):
    """Upstream provider rate-limited the request."""


class MarketDataAuthError(MarketDataError):
    """Authentication/authorization failure when calling upstream."""


class ChartRenderingError(DomainError):
    """Chart rendering failed."""
