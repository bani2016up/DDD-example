"""Domain models — pure value objects with no external dependencies."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class CandleInterval(str, Enum):
    """Supported candle time-frame intervals."""

    MIN_1 = "1min"
    MIN_5 = "5min"
    MIN_15 = "15min"
    HOUR_1 = "1hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"


@dataclass(frozen=True)
class Instrument:
    """A financial instrument identified by its FIGI code."""

    figi: str
    name: str = ""


@dataclass(frozen=True)
class Candle:
    """OHLCV candle — immutable value object."""

    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int


@dataclass(frozen=True)
class TimeRange:
    """A query time window."""

    from_dt: datetime
    to_dt: datetime

    def __post_init__(self) -> None:
        if self.from_dt >= self.to_dt:
            raise ValueError("from_dt must be earlier than to_dt")
