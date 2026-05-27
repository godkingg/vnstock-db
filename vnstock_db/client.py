from pymongo import MongoClient
from pymongo.database import Database

_client: MongoClient | None = None
_db: Database | None = None

def get_db() -> Database:
    if _db is None:
        raise ConnectionError(
            "Chưa kết nối. Hãy gọi vnstock_db.connect(uri) trước."
        )
    return _db

def connect(uri: str, db_name: str = "data"):
    global _client, _db
    _client = MongoClient(uri)
    _db = _client[db_name]
