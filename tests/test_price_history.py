import pytest
from unittest.mock import Mock, patch

from vnstock_db import Stock


def _response(data):
    return Mock(status_code=200, json=Mock(return_value={"Data": {"Data": data}}))


def _row(date_str, close=100.0, open_=100.0, high=101.0, low=99.0, volume=1000):
    return {
        "Symbol": "FPT",
        "Ngay": date_str,
        "GiaDieuChinh": close,
        "GiaDongCua": close,
        "KhoiLuongKhopLenh": volume,
        "GiaMoCua": open_,
        "GiaCaoNhat": high,
        "GiaThapNhat": low,
    }


class TestPriceHistory:
    def test_history_autodetects_exchange(self):
        with patch("vnstock_db.modules.price_history.requests.get", return_value=_response([_row("31/12/2024")])) as mock_get:
            df = Stock("FPT").history(start="2024-01-01", end="2024-12-31")

        assert df.index.name == "Date"
        assert list(df.columns) == ["Open", "High", "Low", "Close", "Adj Close", "Volume"]
        assert mock_get.call_count >= 1

    def test_history_downloads_multiple_pages(self):
        responses = [
            _response([_row("31/12/2024")]),
            _response([_row("30/12/2024")]),
            _response([]),
        ]
        with patch("vnstock_db.modules.price_history.requests.get", side_effect=responses):
            df = Stock("FPT").history(limit=2)

        assert len(df) == 2

    def test_history_drops_duplicates(self):
        rows = [
            _row("31/12/2024"),
            _row("31/12/2024", close=101.0),
            _row("30/12/2024"),
        ]
        with patch("vnstock_db.modules.price_history.requests.get", return_value=_response(rows)):
            df = Stock("FPT").history()

        assert len(df) == 2
        assert not df.index.has_duplicates

    def test_history_limit(self):
        rows = [_row(f"{day:02d}/12/2024") for day in range(1, 6)]
        with patch("vnstock_db.modules.price_history.requests.get", return_value=_response(rows)):
            df = Stock("FPT").history(limit=3)

        assert len(df) == 3

    def test_history_interval_weekly(self):
        rows = [_row(f"{day:02d}/01/2024") for day in range(1, 8)]
        with patch("vnstock_db.modules.price_history.requests.get", return_value=_response(rows)):
            df = Stock("FPT").history(interval="1W")

        assert len(df) >= 1
        assert list(df.columns) == ["Open", "High", "Low", "Close", "Adj Close", "Volume"]

    def test_history_interval_monthly(self):
        rows = [_row(f"{day:02d}/01/2024") for day in range(1, 8)]
        with patch("vnstock_db.modules.price_history.requests.get", return_value=_response(rows)):
            df = Stock("FPT").history(interval="1M")

        assert len(df) >= 1
        assert list(df.columns) == ["Open", "High", "Low", "Close", "Adj Close", "Volume"]
