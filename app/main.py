"""FastAPI application factory."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.v1.routes import router as candles_router

from adapters.mplfinance_adapter import MplfinanceChartAdapter
from adapters.tinkoff_adapter import TinkoffMarketDataAdapter
from config import Settings


def health() -> dict[str, str]:
    return {"status": "ok"}


def _configure_logging() -> None:
    root_logger = logging.getLogger()
    if root_logger.handlers:
        return
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    _configure_logging()
    logger = logging.getLogger(__name__)

    market_data = getattr(app.state, "market_data", None)
    if market_data is not None and hasattr(market_data, "startup"):
        await market_data.startup()

    logger.info("Application startup complete")
    try:
        yield
    finally:
        market_data = getattr(app.state, "market_data", None)
        if market_data is not None and hasattr(market_data, "shutdown"):
            await market_data.shutdown()
        logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    _configure_logging()
    settings = Settings()  # reads .env if present

    app = FastAPI(
        title="Candle Market Data API",
        description=(
            "DDD-based FastAPI backend for fetching and visualising "
            "candlestick data from the Tinkoff Invest API."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )

    # Shared singletons (reused across requests)
    app.state.settings = settings
    app.state.market_data = TinkoffMarketDataAdapter(settings)
    app.state.chart_renderer = MplfinanceChartAdapter()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(candles_router, prefix="/api/v1")

    app.add_api_route("/health", health, tags=["system"])

    return app


app = create_app()
