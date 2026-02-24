"""Application use-cases — orchestrate domain + ports."""

from __future__ import annotations

import asyncio


from domain.exceptions import ChartRenderingError
from domain.models import Candle, CandleInterval, Instrument, TimeRange
from domain.services import CandleService
from ports.chart_renderer import ChartRendererPort
from ports.market_data import MarketDataPort


class GetCandlesUseCase:
    """Fetch candles, optionally resampled to a different interval."""

    def __init__(self, market_data: MarketDataPort) -> None:
        self._market_data = market_data
        self._candle_service = CandleService()

    async def execute(
        self,
        instrument: Instrument,
        interval: CandleInterval,
        time_range: TimeRange,
        resample_to: CandleInterval | None = None,
    ) -> list[Candle]:
        candles = await self._market_data.get_candles(
            instrument=instrument,
            interval=interval,
            time_range=time_range,
        )

        if not candles:
            return []

        if resample_to is not None and resample_to != interval:
            candles = self._candle_service.resample(candles, resample_to)

        return candles


class GetCandleChartUseCase:
    """Fetch candles and render a candlestick chart image."""

    def __init__(
        self,
        market_data: MarketDataPort,
        chart_renderer: ChartRendererPort,
    ) -> None:
        self._get_candles = GetCandlesUseCase(market_data)
        self._chart_renderer = chart_renderer

    async def execute(
        self,
        instrument: Instrument,
        interval: CandleInterval,
        time_range: TimeRange,
        resample_to: CandleInterval | None = None,
    ) -> bytes:
        candles = await self._get_candles.execute(
            instrument=instrument,
            interval=interval,
            time_range=time_range,
            resample_to=resample_to,
        )

        if not candles:
            raise ValueError("No candle data available to render chart")

        try:
            return await asyncio.to_thread(self._chart_renderer.render_candlestick, candles)
        except Exception as exc:
            raise ChartRenderingError(f"Chart rendering failed: {exc}") from exc
