from __future__ import annotations

from typing import Any

import pandas as pd
import requests


CAFEF_URL = "https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/PriceHistory.ashx"
CAFEF_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://cafef.vn/du-lieu/lich-su-giao-dich-fpt-1.chn",
}
EXCHANGE_ORDER = ("HOSE", "HNX", "UPCOM")
REQUEST_TIMEOUT = 15
PAGE_SIZE = 1000
MAX_PAGES = 1000
SUPPORTED_INTERVALS = {"1D": None, "1W": "W", "1M": "ME", "1Y": "YE"}
_EXCHANGE_CACHE: dict[str, str] = {}


class SymbolNotFound(ValueError):
    """Raised when no history data is returned for a symbol on any exchange."""


class CafeFPriceHistoryProvider:
    """Provider implementation for CafeF historical price data."""

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        limit: int | None = None,
        interval: str = "1D",
    ) -> pd.DataFrame:
        """Fetch and normalize historical price data for a symbol."""
        normalized_interval = self._validate_interval(interval)
        exchange = self._find_exchange(symbol)
        rows = self._fetch_all_rows(symbol=symbol, exchange=exchange, start=start, end=end, limit=limit)
        df = self._to_dataframe(rows)

        if start is not None or end is not None:
            df = self._filter_date_range(df, start=start, end=end)

        if limit is not None:
            df = df.tail(limit)

        if normalized_interval is None:
            return df

        return self._resample(df, normalized_interval)

    def _validate_interval(self, interval: str) -> str | None:
        if interval not in SUPPORTED_INTERVALS:
            raise ValueError(f"Unsupported interval: {interval}")
        return SUPPORTED_INTERVALS[interval]

    def _find_exchange(self, symbol: str) -> str:
        cached = _EXCHANGE_CACHE.get(symbol.upper())
        if cached:
            return cached

        for exchange in EXCHANGE_ORDER:
            rows = self._request_page(symbol=symbol, exchange=exchange, page_index=1)
            if rows:
                _EXCHANGE_CACHE[symbol.upper()] = exchange
                return exchange

        raise SymbolNotFound(f"Không tìm thấy dữ liệu cho mã {symbol}")

    def _fetch_all_rows(
        self,
        *,
        symbol: str,
        exchange: str,
        start: str | None = None,
        end: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        page_index = 1

        while page_index <= MAX_PAGES:
            page_rows = self._request_page(
                symbol=symbol,
                exchange=exchange,
                page_index=page_index,
                start=start,
                end=end,
            )
            if not page_rows:
                break

            rows.extend(page_rows)
            if limit is not None and len(rows) >= limit:
                break

            page_index += 1

        if limit is not None:
            return rows[:limit]
        return rows

    def _request_page(
        self,
        *,
        symbol: str,
        exchange: str,
        page_index: int,
        start: str | None = None,
        end: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "ExchangeType": exchange,
            "Symbol": symbol.upper(),
            "PageIndex": page_index,
            "PageSize": PAGE_SIZE,
        }
        if start is not None:
            params["StartDate"] = self._format_date(start)
        if end is not None:
            params["EndDate"] = self._format_date(end)

        response = requests.get(CAFEF_URL, params=params, headers=CAFEF_HEADERS, timeout=REQUEST_TIMEOUT)
        if response.status_code != 200:
            raise RuntimeError(f"CafeF trả về mã trạng thái {response.status_code}")

        try:
            payload = response.json()
        except ValueError as exc:
            raise ValueError("CafeF trả về JSON không hợp lệ") from exc

        if not isinstance(payload, dict):
            raise ValueError("CafeF trả về định dạng JSON không hợp lệ")

        data = payload.get("Data", {}).get("Data")
        if data is None:
            return []
        if not isinstance(data, list):
            raise ValueError("CafeF trả về dữ liệu không đúng định dạng")
        return data

    def _to_dataframe(self, rows: list[dict[str, Any]]) -> pd.DataFrame:
        if not rows:
            return self._empty_frame()

        records = []
        for row in rows:
            try:
                records.append(
                    {
                        "Date": self._parse_date(row.get("Ngay")),
                        "Open": float(row.get("GiaMoCua", 0.0)),
                        "High": float(row.get("GiaCaoNhat", 0.0)),
                        "Low": float(row.get("GiaThapNhat", 0.0)),
                        "Close": float(row.get("GiaDongCua", 0.0)),
                        "Adj Close": float(row.get("GiaDieuChinh", 0.0)),
                        "Volume": int(row.get("KhoiLuongKhopLenh", 0)),
                    }
                )
            except (TypeError, ValueError):
                continue

        if not records:
            return self._empty_frame()

        df = pd.DataFrame(records).set_index("Date")
        df.index.name = "Date"
        df = df.sort_index()
        df = df[~df.index.duplicated(keep="last")]
        return df[["Open", "High", "Low", "Close", "Adj Close", "Volume"]]

    def _filter_date_range(self, df: pd.DataFrame, start: str | None, end: str | None) -> pd.DataFrame:
        if start is not None:
            start_ts = self._parse_date(start)
            df = df.loc[df.index >= start_ts]
        if end is not None:
            end_ts = self._parse_date(end)
            df = df.loc[df.index <= end_ts]
        return df

    def _resample(self, df: pd.DataFrame, rule: str) -> pd.DataFrame:
        aggregated = (
            df.resample(rule)
            .agg(
                {
                    "Open": "first",
                    "High": "max",
                    "Low": "min",
                    "Close": "last",
                    "Adj Close": "last",
                    "Volume": "sum",
                }
            )
            .dropna()
        )
        aggregated["Volume"] = aggregated["Volume"].astype("int64")
        return aggregated[["Open", "High", "Low", "Close", "Adj Close", "Volume"]]

    def _empty_frame(self) -> pd.DataFrame:
        columns = ["Open", "High", "Low", "Close", "Adj Close", "Volume"]
        return pd.DataFrame(columns=columns, index=pd.DatetimeIndex([], name="Date", dtype="datetime64[ns]"))

    def _parse_date(self, value: Any) -> pd.Timestamp:
        if isinstance(value, pd.Timestamp):
            return value
        if isinstance(value, str):
            text = value.strip()
            if len(text) == 10 and "-" in text:
                year, month, day = text.split("-", 2)
                return pd.Timestamp(year=int(year), month=int(month), day=int(day))
            day, month, year = text.split("/", 2)
            return pd.Timestamp(year=int(year), month=int(month), day=int(day))
        raise ValueError(f"Không thể parse ngày: {value}")

    def _format_date(self, value: str) -> str:
        parsed = self._parse_date(value)
        return parsed.strftime("%d/%m/%Y")


class PriceHistory:
    """Public wrapper that exposes a provider-backed history API."""

    def __init__(self, symbol: str, provider: CafeFPriceHistoryProvider | None = None):
        self.symbol = symbol.upper()
        self._provider = provider or CafeFPriceHistoryProvider()

    def history(
        self,
        start: str | None = None,
        end: str | None = None,
        limit: int | None = None,
        interval: str = "1D",
    ) -> pd.DataFrame:
        """Retrieve historical OHLCV data for the configured symbol."""
        if limit is not None and (start is not None or end is not None):
            raise ValueError("limit không thể dùng chung với start/end")
        return self._provider.fetch(
            symbol=self.symbol,
            start=start,
            end=end,
            limit=limit,
            interval=interval,
        )
