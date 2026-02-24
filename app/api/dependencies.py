"""FastAPI dependency injection wiring."""

from __future__ import annotations

from functools import lru_cache

from fastapi import Request

from application.use_cases import GetCandleChartUseCase, GetCandlesUseCase
from config import Settings
from ports.chart_renderer import ChartRendererPort
from ports.market_data import MarketDataPort


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


def get_market_data_adapter(request: Request) -> MarketDataPort:
    return request.app.state.market_data


def get_chart_renderer(request: Request) -> ChartRendererPort:
    return request.app.state.chart_renderer


def get_candles_use_case(request: Request) -> GetCandlesUseCase:
    return GetCandlesUseCase(market_data=get_market_data_adapter(request))


def get_candle_chart_use_case(request: Request) -> GetCandleChartUseCase:
    return GetCandleChartUseCase(
        market_data=get_market_data_adapter(request),
        chart_renderer=get_chart_renderer(request),
    )
