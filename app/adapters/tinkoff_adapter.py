"""Tinkoff Invest API adapter — implements MarketDataPort.

Uses the gRPC-based ``tinkoff-investments`` (invest-python) SDK with
``AsyncClient`` against the live Tinkoff Invest API v2.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any, Final, cast

from config import Settings
from domain.exceptions import (
    MarketDataAuthError,
    MarketDataRateLimitError,
    MarketDataTimeoutError,
    MarketDataUnavailableError,
)
from domain.models import Candle, CandleInterval, Instrument, TimeRange
from ports.market_data import MarketDataPort

from cachetools import TTLCache
from grpc import StatusCode
from grpc.aio import AioRpcError
from tinkoff.invest import AsyncClient
from tinkoff.invest import CandleInterval as SdkCandleInterval

SDK_NAME: Final[str] = "tinkoff-investments"

# Mapping from our domain interval → SDK CandleInterval enum.
_SDK_INTERVAL_MAP: dict[CandleInterval, SdkCandleInterval] = {
    CandleInterval.MIN_1: SdkCandleInterval.CANDLE_INTERVAL_1_MIN,
    CandleInterval.MIN_5: SdkCandleInterval.CANDLE_INTERVAL_5_MIN,
    CandleInterval.MIN_15: SdkCandleInterval.CANDLE_INTERVAL_15_MIN,
    CandleInterval.HOUR_1: SdkCandleInterval.CANDLE_INTERVAL_HOUR,
    CandleInterval.DAY: SdkCandleInterval.CANDLE_INTERVAL_DAY,
    CandleInterval.WEEK: SdkCandleInterval.CANDLE_INTERVAL_WEEK,
    CandleInterval.MONTH: SdkCandleInterval.CANDLE_INTERVAL_MONTH,
}


def _quotation_to_float(quotation: Any) -> float:
    """Convert a Tinkoff ``Quotation`` protobuf to a plain float."""
    return float(quotation.units) + float(quotation.nano) / 1_000_000_000


class TinkoffMarketDataAdapter(MarketDataPort):
    """Fetches candle data via the Tinkoff Invest gRPC API.

    Uses the async ``tinkoff.invest.AsyncClient`` so it integrates
    natively with the FastAPI event loop — no thread-pool needed.
    """

    def __init__(self, settings: Settings) -> None:
        self._token = settings.tinkoff_token or ""
        self._app_name = "ddd-fastapi-candles"
        self._timeout_seconds = float(settings.tinkoff_timeout_seconds)
        self._cache: TTLCache[tuple[str, str, str, str], list[Candle]] = TTLCache(
            maxsize=int(settings.market_data_cache_maxsize),
            ttl=int(settings.market_data_cache_ttl_seconds),
        )
        self._cache_lock = asyncio.Lock()

        self._client_cm: AsyncClient | None = None
        self._client: Any | None = None
        self._client_lock = asyncio.Lock()

        self._logger = logging.getLogger(__name__)

    async def startup(self) -> None:
        """Initialize and reuse a single gRPC client/channel."""
        async with self._client_lock:
            if self._client is not None:
                return
            self._client_cm = AsyncClient(self._token, app_name=self._app_name)
            aenter = cast(Callable[[], Awaitable[Any]], getattr(self._client_cm, "__aenter__"))
            self._client = await aenter()
            self._logger.info("Tinkoff gRPC client initialised")

    async def shutdown(self) -> None:
        """Close the shared gRPC client/channel."""
        async with self._client_lock:
            if self._client_cm is None:
                self._client = None
                return
            aexit = cast(
                Callable[[object | None, BaseException | None, object | None], Awaitable[bool]],
                getattr(self._client_cm, "__aexit__"),
            )
            await aexit(None, None, None)
            self._client_cm = None
            self._client = None
            self._logger.info("Tinkoff gRPC client closed")

    # ── MarketDataPort implementation ──────────────────────────────────

    async def get_candles(
        self,
        instrument: Instrument,
        interval: CandleInterval,
        time_range: TimeRange,
    ) -> list[Candle]:
        """Fetch candles from Tinkoff and map them to domain objects."""
        sdk_interval = self._resolve_sdk_interval(interval)

        cache_key = (
            instrument.figi,
            interval.value,
            time_range.from_dt.isoformat(),
            time_range.to_dt.isoformat(),
        )
        async with self._cache_lock:
            cached = self._cache.get(cache_key)
        if cached is not None:
            return list(cached)

        client = self._client

        # Fallback: allow direct use without lifespan startup (tests/CLI),
        # but prefer shared client via startup().
        if client is None:
            async with AsyncClient(self._token, app_name=self._app_name) as temp_client:
                candles = await self._fetch_candles(
                    client=temp_client,
                    instrument=instrument,
                    sdk_interval=sdk_interval,
                    time_range=time_range,
                )
        else:
            candles = await self._fetch_candles(
                client=client,
                instrument=instrument,
                sdk_interval=sdk_interval,
                time_range=time_range,
            )

        async with self._cache_lock:
            self._cache[cache_key] = list(candles)
        return candles

    async def _fetch_candles(
        self,
        client: Any,
        instrument: Instrument,
        sdk_interval: SdkCandleInterval,
        time_range: TimeRange,
    ) -> list[Candle]:
        try:
            candles: list[Candle] = []
            async with asyncio.timeout(self._timeout_seconds):
                async for c in client.get_all_candles(
                    instrument_id=instrument.figi,
                    from_=time_range.from_dt,
                    to=time_range.to_dt,
                    interval=sdk_interval,
                ):
                    candles.append(
                        Candle(
                            time=c.time,
                            open=_quotation_to_float(c.open),
                            high=_quotation_to_float(c.high),
                            low=_quotation_to_float(c.low),
                            close=_quotation_to_float(c.close),
                            volume=c.volume,
                        )
                    )
            return candles
        except TimeoutError as exc:
            raise MarketDataTimeoutError("Tinkoff API timed out") from exc
        except AioRpcError as exc:
            code = exc.code()
            if code == StatusCode.DEADLINE_EXCEEDED:
                raise MarketDataTimeoutError("Tinkoff API deadline exceeded") from exc
            if code == StatusCode.UNAVAILABLE:
                raise MarketDataUnavailableError("Tinkoff API unavailable") from exc
            if code == StatusCode.RESOURCE_EXHAUSTED:
                raise MarketDataRateLimitError("Tinkoff API rate limit exceeded") from exc
            if code in (StatusCode.UNAUTHENTICATED, StatusCode.PERMISSION_DENIED):
                raise MarketDataAuthError("Tinkoff API auth failed") from exc
            raise MarketDataUnavailableError(f"Tinkoff API RPC error: {code}") from exc
        except Exception as exc:
            raise MarketDataUnavailableError(f"Tinkoff API error: {exc}") from exc

    # ── Private helpers ────────────────────────────────────────────────

    @staticmethod
    def _resolve_sdk_interval(interval: CandleInterval) -> SdkCandleInterval:
        """Map domain CandleInterval → SDK CandleInterval enum value."""
        sdk_val = _SDK_INTERVAL_MAP.get(interval)
        if sdk_val is None:
            raise ValueError(f"Unsupported interval for Tinkoff SDK: {interval}")
        return sdk_val
