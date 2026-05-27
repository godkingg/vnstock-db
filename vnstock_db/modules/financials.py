import pandas as pd
from ..client import get_db

VALID_REPORTS = {"income_statement", "balance_sheet", "cash_flow"}

class Financials:
    def __init__(self, symbol: str):
        self._symbol = symbol.upper()
        self._db = get_db()

    def _query(self, report_type: str, years=None, items=None) -> pd.DataFrame:
        if report_type not in VALID_REPORTS:
            raise ValueError(f"report_type phải là một trong: {VALID_REPORTS}")

        query = {
            "symbol": self._symbol,
            "report_type": report_type,
            "period_type": "year",
        }
        if years:
            query["year"] = {"$in": years}
        if items:
            query["item_id"] = {"$in": items}

        docs = list(self._db["financials"].find(query, {"_id": 0}))
        if not docs:
            return pd.DataFrame()

        df = pd.DataFrame(docs)[["item_id", "item_vi", "year", "value"]]
        return df.pivot_table(
            index=["item_id", "item_vi"],
            columns="year",
            values="value",
        ).reset_index().rename_axis(None, axis=1)

    def income_statement(self, years=None, items=None) -> pd.DataFrame:
        """Báo cáo kết quả hoạt động kinh doanh."""
        return self._query("income_statement", years, items)

    def balance_sheet(self, years=None, items=None) -> pd.DataFrame:
        """Bảng cân đối kế toán."""
        return self._query("balance_sheet", years, items)

    def cash_flow(self, years=None, items=None) -> pd.DataFrame:
        """Báo cáo lưu chuyển tiền tệ."""
        return self._query("cash_flow", years, items)

    @staticmethod
    def compare(
        symbols: list[str],
        report_type: str,
        item_id: str,
        years: list[int] = None,
    ) -> pd.DataFrame:
        """
        So sánh 1 chỉ tiêu giữa nhiều mã.
        Ví dụ:
            Financials.compare(["HPG","HSG","NKG"], "income_statement", "gross_profit")
        """
        db = get_db()
        query = {
            "symbol": {"$in": [s.upper() for s in symbols]},
            "report_type": report_type,
            "item_id": item_id,
            "period_type": "year",
        }
        if years:
            query["year"] = {"$in": years}

        docs = list(db["financials"].find(query, {"_id": 0}))
        if not docs:
            return pd.DataFrame()

        df = pd.DataFrame(docs)[["symbol", "year", "value"]]
        return df.pivot_table(
            index="symbol", columns="year", values="value"
        ).rename_axis(None, axis=1)
