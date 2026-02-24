"""Pydantic schemas for API request validation and response serialization."""

from __future__ import annotations

from datetime import datetime


from pydantic import BaseModel, Field

from domain.models import CandleInterval


class CandleQueryParams(BaseModel):
    """Query parameters for candle endpoints."""

    figi: str = Field(
        ...,
        description="FIGI identifier of the instrument (e.g. BBG004730N88 for Sberbank)",
        examples=["BBG004730N88"],
    )
    interval: CandleInterval = Field(
        default=CandleInterval.HOUR_1,
        description="Candle time-frame interval",
    )
    from_dt: datetime | None = Field(
        default=None,
        alias="from",
        description="Start of time range (UTC). Defaults to 10 days ago.",
    )
    to_dt: datetime | None = Field(
        default=None,
        alias="to",
        description="End of time range (UTC). Defaults to now.",
    )
    resample_to: CandleInterval | None = Field(
        default=None,
        description="If set, resample the fetched candles to this interval",
    )

    class Config:
        populate_by_name = True


class CandleResponse(BaseModel):
    """Single candle in the API response."""

    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int


class CandlelistResponse(BaseModel):
    """Wrapper for a list of candles."""

    figi: str
    interval: str
    count: int
    candles: list[CandleResponse]
