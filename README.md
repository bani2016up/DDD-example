# DDD-example

FastAPI service that fetches OHLCV candles from the Tinkoff Invest API and returns:

- JSON candle lists
- Rendered candlestick charts (PNG)

The codebase is organized in a DDD-ish / ports-and-adapters style (`domain/`, `ports/`, `adapters/`, `application/`, `api/`).

## Requirements

- Python `3.12+` (see `pyproject.toml`)
- [`uv`](https://docs.astral.sh/uv/) installed

## Setup

From the repo root:

```bash
uv sync
```

### Environment variables

Configuration is loaded via Pydantic Settings from environment variables (and/or an `.env` file).

Create `app/.env` (or export env vars in your shell):

```dotenv
TINKOFF_TOKEN=your_token_here
```

Notes:

- `TINKOFF_TOKEN` is required at runtime for real API calls.

## Run (development)

Run the app from the `app/` directory (this is important for imports):

```bash
cd app
uv run uvicorn main:app --port 5500 --reload
```

Open:

- http://127.0.0.1:5500/docs (Swagger UI)
- http://127.0.0.1:5500/redoc

## API

Base prefix: `/api/v1`

### Health

- `GET /health`

### Candles

- `GET /api/v1/candles`

  - Query params:
    - `figi` (required)
    - `interval` (optional, default: `HOUR_1`)
    - `from` / `to` (optional ISO-8601 datetimes)
    - `resample_to` (optional)
- `GET /api/v1/candles/chart`

  - Same query params, returns `image/png`

Example:

```bash
curl 'http://127.0.0.1:5500/api/v1/candles?figi=BBG004730N88&interval=HOUR_1'
```

## Project layout

- `app/main.py` — FastAPI app factory
- `app/api/` — HTTP routes + schemas
- `app/application/` — use cases
- `app/domain/` — domain models/exceptions/services
- `app/ports/` — interfaces (market data, chart renderer)
- `app/adapters/` — integrations (Tinkoff, mplfinance)

## Troubleshooting

- **Pylance “missing imports”**: open the workspace at the repo root and keep running from `app/` as shown above.
- **401/permission errors**: verify `TINKOFF_TOKEN` and that it has access.
