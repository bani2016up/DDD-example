"""FastAPI routes for candle data."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response

from api.dependencies import get_candle_chart_use_case, get_candles_use_case
from api.v1.schemas import CandlelistResponse, CandleResponse
from application.use_cases import GetCandleChartUseCase, GetCandlesUseCase
from domain.exceptions import (
    ChartRenderingError,
    MarketDataAuthError,
    MarketDataRateLimitError,
    MarketDataTimeoutError,
    MarketDataUnavailableError,
)
from domain.models import CandleInterval, Instrument, TimeRange

router = APIRouter(prefix="/candles", tags=["candles"])


def _build_time_range(
    from_dt: datetime | None,
    to_dt: datetime | None,
) -> TimeRange:
    """Build a TimeRange with sensible defaults."""
    now = datetime.now(timezone.utc)
    if to_dt is None:
        to_dt = now
    if from_dt is None:
        from_dt = to_dt - timedelta(days=10)

    # Ensure timezone awareness
    if from_dt.tzinfo is None:
        from_dt = from_dt.replace(tzinfo=timezone.utc)
    if to_dt.tzinfo is None:
        to_dt = to_dt.replace(tzinfo=timezone.utc)

    return TimeRange(from_dt=from_dt, to_dt=to_dt)


@router.get(
    "",
    response_model=CandlelistResponse,
    summary="Fetch OHLCV candles",
    description="Retrieve candle data for a given instrument and interval.",
)
async def get_candles(
    figi: str = Query(
        ...,
        description="FIGI identifier (e.g. BBG004730N88)",
        examples=["BBG004730N88"],
    ),
    interval: CandleInterval = Query(
        default=CandleInterval.HOUR_1,
        description="Candle interval",
    ),
    from_dt: datetime | None = Query(
        default=None,
        alias="from",
        description="Start of time range (UTC ISO 8601). Defaults to 10 days ago.",
    ),
    to_dt: datetime | None = Query(
        default=None,
        alias="to",
        description="End of time range (UTC ISO 8601). Defaults to now.",
    ),
    resample_to: CandleInterval | None = Query(
        default=None,
        description="Resample candles to this interval after fetching",
    ),
    use_case: GetCandlesUseCase = Depends(get_candles_use_case),
) -> CandlelistResponse:
    instrument = Instrument(figi=figi)

    try:
        time_range = _build_time_range(from_dt, to_dt)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    try:
        candles = await use_case.execute(
            instrument=instrument,
            interval=interval,
            time_range=time_range,
            resample_to=resample_to,
        )
    except MarketDataAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    except MarketDataRateLimitError as exc:
        raise HTTPException(status_code=429, detail=str(exc))
    except MarketDataTimeoutError as exc:
        raise HTTPException(status_code=504, detail=str(exc))
    except MarketDataUnavailableError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


    return CandlelistResponse(
        figi=figi,
        interval=interval.value,
        count=len(candles),
        candles=[
            CandleResponse(
                time=c.time,
                open=c.open,
                high=c.high,
                low=c.low,
                close=c.close,
                volume=c.volume,
            )
            for c in candles
        ],
    )


@router.get(
    "/chart",
    summary="Render candlestick chart",
    description="Return a candlestick chart as a PNG image.",
    responses={200: {"content": {"image/png": {}}}},
)
async def get_candle_chart(
    figi: str = Query(
        ...,
        description="FIGI identifier (e.g. BBG004730N88)",
        examples=["BBG004730N88"],
    ),
    interval: CandleInterval = Query(
        default=CandleInterval.HOUR_1,
        description="Candle interval",
    ),
    from_dt: datetime | None = Query(
        default=None,
        alias="from",
        description="Start of time range (UTC ISO 8601). Defaults to 10 days ago.",
    ),
    to_dt: datetime | None = Query(
        default=None,
        alias="to",
        description="End of time range (UTC ISO 8601). Defaults to now.",
    ),
    resample_to: CandleInterval | None = Query(
        default=None,
        description="Resample candles to this interval after fetching",
    ),
    use_case: GetCandleChartUseCase = Depends(get_candle_chart_use_case),
) -> Response:
    instrument = Instrument(figi=figi)

    try:
        time_range = _build_time_range(from_dt, to_dt)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    try:
        image_bytes = await use_case.execute(
            instrument=instrument,
            interval=interval,
            time_range=time_range,
            resample_to=resample_to,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except MarketDataAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    except MarketDataRateLimitError as exc:
        raise HTTPException(status_code=429, detail=str(exc))
    except MarketDataTimeoutError as exc:
        raise HTTPException(status_code=504, detail=str(exc))
    except MarketDataUnavailableError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except ChartRenderingError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return Response(content=image_bytes, media_type="image/png")
