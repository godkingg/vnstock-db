import pandas as pd
from ..client import get_db

class Company:
    def __init__(self, symbol: str):
        self._symbol = symbol.upper()
        self._db = get_db()

    def overview(self) -> dict:
        """Thông tin tổng quan công ty."""
        return self._db["company_overview"].find_one(
            {"symbol": self._symbol}, {"_id": 0}
        )

    def shareholders(self, top_n: int = 10) -> pd.DataFrame:
        """Danh sách cổ đông lớn."""
        doc = self._db["company_shareholders"].find_one(
            {"symbol": self._symbol}
        )
        if not doc:
            return pd.DataFrame()
        return (
            pd.DataFrame(doc["data"])
            .nlargest(top_n, "share_own_percent")
            .reset_index(drop=True)
        )

    def subsidiaries(self) -> pd.DataFrame:
        """Công ty con & liên kết."""
        doc = self._db["company_subsidiaries"].find_one(
            {"symbol": self._symbol}
        )
        if not doc:
            return pd.DataFrame()
        return pd.DataFrame(doc["data"])
