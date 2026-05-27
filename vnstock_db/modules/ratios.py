import pandas as pd
from ..client import get_db

class Ratios:
    def __init__(self, symbol: str):
        self._symbol = symbol.upper()
        self._db = get_db()

    # ratios.py — sửa pivot cho khớp với schema mới (không có item_vi)
    def get(self, items=None, years=None):
        query = {"symbol": self._symbol, "period_type": "year"}
        if items:
            query["item_id"] = {"$in": items}
        if years:
            query["year"] = {"$in": years}

        docs = list(self._db["ratios"].find(query, {"_id": 0}))
        if not docs:
            return pd.DataFrame()

        df = pd.DataFrame(docs)[["item_id", "year", "value"]]
        return df.pivot_table(
            index="item_id",
            columns="year",
            values="value",
        ).reset_index().rename_axis(None, axis=1)

    @staticmethod
    def rank(
        item_id: str,
        year: int,
        top_n: int = 20,
        ascending: bool = False,
    ) -> pd.DataFrame:
        """
        Xếp hạng các mã theo 1 chỉ số.
        Ví dụ:
            Ratios.rank("roe", 2024, top_n=20)
        """
        db = get_db()
        docs = list(db["ratios"].find(
            {"item_id": item_id, "year": year, "period_type": "year"},
            {"_id": 0, "symbol": 1, "value": 1}
        ))
        if not docs:
            return pd.DataFrame()

        return (
            pd.DataFrame(docs)
            .sort_values("value", ascending=ascending)
            .head(top_n)
            .reset_index(drop=True)
        )
