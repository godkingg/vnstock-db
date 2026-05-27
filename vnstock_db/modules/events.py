import pandas as pd
from ..client import get_db

class Events:
    def __init__(self, symbol: str):
        self._symbol = symbol.upper()
        self._db = get_db()

    def get(
        self,
        event_types: list[str] = None,
        from_date: str = None,
        to_date: str = None,
    ) -> pd.DataFrame:
        """
        Lấy sự kiện công ty.
        Ví dụ:
            stock.events.get(event_types=["DIV"])          # cổ tức
            stock.events.get(event_types=["AGME"])         # ĐHĐCĐ
            stock.events.get(from_date="2025-01-01")
        """
        query = {"symbol": self._symbol}
        if event_types:
            query["event_code"] = {"$in": event_types}
        if from_date or to_date:
            query["public_date"] = {}
            if from_date:
                query["public_date"]["$gte"] = from_date
            if to_date:
                query["public_date"]["$lte"] = to_date

        docs = list(self._db["events"].find(query, {"_id": 0}))
        return pd.DataFrame(docs)

    def news(self, limit: int = 20) -> pd.DataFrame:
        """Tin tức gần nhất."""
        docs = list(
            self._db["news"]
            .find({"symbol": self._symbol}, {"_id": 0})
            .sort("public_date", -1)
            .limit(limit)
        )
        return pd.DataFrame(docs)
