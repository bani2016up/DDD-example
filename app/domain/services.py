"""Domain services — pure business logic with no I/O."""

from __future__ import annotations

from datetime import datetime
from typing import Any, cast

from domain.models import Candle, CandleInterval


# Mapping from CandleInterval to pandas resample rule.
_RESAMPLE_RULES: dict[CandleInterval, str] = {
    CandleInterval.MIN_1: "1min",
    CandleInterval.MIN_5: "5min",
    CandleInterval.MIN_15: "15min",
    CandleInterval.HOUR_1: "1h",

    CandleInterval.DAY: "1D",
    CandleInterval.WEEK: "1W",
    CandleInterval.MONTH: "1ME",
}


class CandleService:
    """Stateless domain service for candle transformations."""

    @staticmethod
    def resample(
        candles: list[Candle],
        target_interval: CandleInterval,
    ) -> list[Candle]:
        """Resample a list of candles to *target_interval*.

        This is useful when the upstream API does not natively support a
        particular interval (e.g. 4-hour candles) — you can fetch hourly
        candles and resample them here.

        The implementation uses *pandas* for the heavy lifting but keeps
        the interface in pure domain objects.
        """
        if not candles:
            return []

        import pandas as pd

        df = pd.DataFrame(
            [
                {
                    "Date": c.time,
                    "Open": c.open,
                    "High": c.high,
                    "Low": c.low,
                    "Close": c.close,
                    "Volume": c.volume,
                }
                for c in candles
            ]
        )

        df["Date"] = pd.to_datetime(df["Date"], utc=True)
        df.set_index("Date", inplace=True)
        df.sort_index(inplace=True)

        rule = _RESAMPLE_RULES.get(target_interval)
        if rule is None:
            raise ValueError(f"Unsupported resample interval: {target_interval}")

        resampled = (
            df.resample(rule)
            .agg(
                {
                    "Open": "first",
                    "High": "max",
                    "Low": "min",
                    "Close": "last",
                    "Volume": "sum",
                }
            )
            .dropna()
        )

        result: list[Candle] = []
        for idx, row in resampled.iterrows():
            idx_any = cast(Any, idx)
            ts = cast(datetime, idx_any.to_pydatetime())
            open_val: Any = row["Open"]
            high_val: Any = row["High"]
            low_val: Any = row["Low"]
            close_val: Any = row["Close"]
            vol_val: Any = row["Volume"]
            result.append(
                Candle(
                    time=ts,
                    open=float(open_val),
                    high=float(high_val),
                    low=float(low_val),
                    close=float(close_val),
                    volume=int(vol_val),
                )
            )
        return result
