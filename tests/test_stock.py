"""
Unit tests cho vnstock_db
"""
import pytest
from unittest.mock import MagicMock, patch, Mock
import pandas as pd
from datetime import datetime

# Giả lập các module trước khi import
import sys

mock_mongo = MagicMock()
sys.modules['pymongo'] = mock_mongo
sys.modules['pymongo.errors'] = MagicMock()

import vnstock_db
from vnstock_db import Stock, Financials, Ratios
from vnstock_db.modules.company import Company
from vnstock_db.modules.events import Events


@pytest.fixture
def mock_db():
    """Tạo mock database connection."""
    with patch('vnstock_db.client.get_db') as mock_get_db:
        mock_db_instance = MagicMock()
        mock_get_db.return_value = mock_db_instance
        yield mock_db_instance


class TestCompany:
    def test_company_overview(self, mock_db):
        """Test lấy thông tin tổng quan công ty."""
        mock_db["company_overview"].find_one.return_value = {
            "symbol": "HPG",
            "name": "Hòa Phát",
            "sector": "Thép"
        }
        
        company = Company("hpg")
        result = company.overview()
        
        assert result["symbol"] == "HPG"
        assert result["name"] == "Hòa Phát"
        mock_db["company_overview"].find_one.assert_called_once()

    def test_company_shareholders(self, mock_db):
        """Test lấy danh sách cổ đông lớn."""
        mock_db["company_shareholders"].find_one.return_value = {
            "data": [
                {"name": "Cty A", "share_own_percent": 30.5},
                {"name": "Cty B", "share_own_percent": 20.3},
            ]
        }
        
        company = Company("HPG")
        result = company.shareholders(top_n=1)
        
        assert len(result) == 1
        assert result.iloc[0]["name"] == "Cty A"

    def test_company_subsidiaries(self, mock_db):
        """Test lấy danh sách công ty con."""
        mock_db["company_subsidiaries"].find_one.return_value = {
            "data": [
                {"name": "Con 1", "ownership": 100},
                {"name": "Con 2", "ownership": 50},
            ]
        }
        
        company = Company("HPG")
        result = company.subsidiaries()
        
        assert len(result) == 2
        assert result.iloc[0]["name"] == "Con 1"


class TestFinancials:
    def test_income_statement(self, mock_db):
        """Test lấy báo cáo kết quả hoạt động kinh doanh."""
        mock_db["financials"].find.return_value = [
            {
                "item_id": "revenue",
                "item_vi": "Doanh thu",
                "year": 2024,
                "value": 1000000
            },
            {
                "item_id": "revenue",
                "item_vi": "Doanh thu",
                "year": 2023,
                "value": 900000
            }
        ]
        
        financials = Financials("HPG")
        result = financials.income_statement()
        
        assert not result.empty
        mock_db["financials"].find.assert_called()

    def test_invalid_report_type(self, mock_db):
        """Test lỗi khi report_type không hợp lệ."""
        financials = Financials("HPG")
        
        with pytest.raises(ValueError):
            financials._query("invalid_type")

    def test_compare_multiple_symbols(self, mock_db):
        """Test so sánh chỉ tiêu giữa nhiều mã."""
        mock_db["financials"].find.return_value = [
            {"symbol": "HPG", "year": 2024, "value": 1000000},
            {"symbol": "HSG", "year": 2024, "value": 900000},
        ]
        
        result = Financials.compare(
            ["HPG", "HSG"],
            "income_statement",
            "revenue",
            years=[2024]
        )
        
        assert not result.empty


class TestRatios:
    def test_ratios_get(self, mock_db):
        """Test lấy chỉ số tài chính."""
        mock_db["ratios"].find.return_value = [
            {
                "item_id": "roe",
                "item_vi": "Lợi nhuận trên vốn chủ sở hữu",
                "year": 2024,
                "value": 25.5
            }
        ]
        
        ratios = Ratios("HPG")
        result = ratios.get(items=["roe"])
        
        assert not result.empty

    def test_ratios_rank(self, mock_db):
        """Test xếp hạng các mã theo chỉ số."""
        mock_db["ratios"].find.return_value = [
            {"symbol": "HPG", "value": 25.5},
            {"symbol": "HSG", "value": 22.0},
            {"symbol": "NKG", "value": 20.5},
        ]
        
        result = Ratios.rank("roe", 2024, top_n=2)
        
        assert len(result) == 2
        assert result.iloc[0]["symbol"] == "HPG"


class TestEvents:
    def test_events_get(self, mock_db):
        """Test lấy sự kiện công ty."""
        mock_db["events"].find.return_value = [
            {
                "symbol": "HPG",
                "event_code": "DIV",
                "public_date": "2025-06-01",
                "value": 5000
            }
        ]
        
        events = Events("HPG")
        result = events.get(event_types=["DIV"])
        
        assert len(result) == 1
        assert result.iloc[0]["event_code"] == "DIV"

    def test_events_news(self, mock_db):
        """Test lấy tin tức gần nhất."""
        mock_db["news"].find.return_value.sort.return_value.limit.return_value = [
            {"symbol": "HPG", "title": "Tin tức 1", "public_date": "2025-06-01"},
            {"symbol": "HPG", "title": "Tin tức 2", "public_date": "2025-05-31"},
        ]
        
        events = Events("HPG")
        result = events.news(limit=2)
        
        assert len(result) == 2


class TestStock:
    def test_stock_initialization(self, mock_db):
        """Test khởi tạo Stock object."""
        stock = Stock("hpg")
        
        assert stock.symbol == "HPG"
        assert isinstance(stock.company, Company)
        assert isinstance(stock.financials, Financials)
        assert isinstance(stock.ratios, Ratios)
        assert isinstance(stock.events, Events)

    def test_stock_repr(self, mock_db):
        """Test __repr__ method."""
        stock = Stock("HPG")
        assert repr(stock) == "Stock('HPG')"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
