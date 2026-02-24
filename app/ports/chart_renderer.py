"""Port (interface) for rendering charts."""

from __future__ import annotations

from abc import ABC, abstractmethod


from domain.models import Candle


class ChartRendererPort(ABC):
    """Abstract chart renderer — returns image bytes."""

    @abstractmethod
    def render_candlestick(self, candles: list[Candle]) -> bytes:
        """Render a candlestick chart and return it as PNG bytes."""
        ...
