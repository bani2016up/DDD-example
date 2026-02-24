"""Mplfinance chart renderer adapter — implements ChartRendererPort."""

from __future__ import annotations

import io
from domain.models import Candle
from ports.chart_renderer import ChartRendererPort

import matplotlib

matplotlib.use("Agg")  # non-interactive backend for server use

import mplfinance as mpf
import pandas as pd


class MplfinanceChartAdapter(ChartRendererPort):
    """Renders candlestick charts using *mplfinance* and returns PNG bytes."""

    def render_candlestick(self, candles: list[Candle]) -> bytes:
        """Build a candlestick+volume chart and return it as PNG bytes."""

        if not candles:
            raise ValueError("Cannot render chart from an empty candle list")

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

        buf = io.BytesIO()
        mpf.plot(
            df,
            type="candle",
            volume=True,
            style="charles",
            savefig=dict(fname=buf, dpi=150, bbox_inches="tight"),
        )
        buf.seek(0)
        return buf.read()
