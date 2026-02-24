"""Port (interface) for fetching market data."""

from __future__ import annotations

from abc import ABC, abstractmethod


from domain.models import Candle, CandleInterval, Instrument, TimeRange


class MarketDataPort(ABC):
    """Abstract gateway to a market-data provider."""

    @abstractmethod
    async def get_candles(
        self,
        instrument: Instrument,
        interval: CandleInterval,
        time_range: TimeRange,
    ) -> list[Candle]:
        """Fetch OHLCV candles for *instrument* over *time_range*."""
        ...
