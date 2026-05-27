# crawl_hose.py
import time
import logging
import pandas as pd
from datetime import datetime
from pymongo import MongoClient, UpdateOne
from vnstock import Listing, Company, Finance, register_user
from dotenv import load_dotenv
import os

load_dotenv()

# ── CONFIG ────────────────────────────────────────────────────────
VNSTOCK_API_KEY = os.getenv("VNSTOCK_API_KEY")
register_user(VNSTOCK_API_KEY)

MONGO_URI       = os.getenv("MONGO_URI")
DB_NAME   = "data"
DELAY     = 2      # giây giữa mỗi mã (rate limit 60 req/phút)
EXCHANGE  = "HOSE"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("crawl.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger(__name__)

client = MongoClient(MONGO_URI)
db     = client[DB_NAME]


# ── HELPER: UPSERT NHIỀU DOCS ─────────────────────────────────────
def upsert_many(collection: str, docs: list, key_fields: list):
    """Upsert danh sách docs theo key_fields."""
    if not docs:
        return
    ops = [
        UpdateOne(
            {k: d[k] for k in key_fields},
            {"$set": d},
            upsert=True
        )
        for d in docs
    ]
    db[collection].bulk_write(ops, ordered=False)


# ── 1. COMPANY ────────────────────────────────────────────────────
def load_company(symbol: str):
    company = Company(symbol=symbol, source="VCI")

    # Overview
    try:
        df = company.overview()
        if not df.empty:
            doc = df.iloc[0].to_dict()
            doc["symbol"]     = symbol
            doc["updated_at"] = datetime.utcnow()
            db["company_overview"].update_one(
                {"symbol": symbol}, {"$set": doc}, upsert=True
            )
    except Exception as e:
        log.warning(f"  [{symbol}] overview: {e}")

    # Shareholders
    try:
        df = company.shareholders()
        if not df.empty:
            db["company_shareholders"].update_one(
                {"symbol": symbol},
                {"$set": {
                    "symbol":     symbol,
                    "data":       df.to_dict("records"),
                    "updated_at": datetime.utcnow()
                }},
                upsert=True
            )
    except Exception as e:
        log.warning(f"  [{symbol}] shareholders: {e}")

    # Subsidiaries
    try:
        df = company.subsidiaries()
        if not df.empty:
            db["company_subsidiaries"].update_one(
                {"symbol": symbol},
                {"$set": {
                    "symbol":     symbol,
                    "data":       df.to_dict("records"),
                    "updated_at": datetime.utcnow()
                }},
                upsert=True
            )
    except Exception as e:
        log.warning(f"  [{symbol}] subsidiaries: {e}")


# ── 2. FINANCIALS ─────────────────────────────────────────────────
def wide_to_long(df, symbol: str, report_type: str) -> list[dict]:
    meta_cols = {"item", "item_en", "item_id"}
    records   = []
    for _, row in df.iterrows():
        for col in df.columns:
            if col in meta_cols:
                continue
            val = row[col]
            try:
                if pd.isna(val):
                    continue
            except:
                continue
            try:
                year = int(str(col).split("-")[0])
            except:
                continue
            records.append({
                "symbol":      symbol,
                "report_type": report_type,
                "period_type": "year",
                "year":        year,
                "item_id":     str(row.get("item_id", "")),
                "item_vi":     str(row.get("item", "")),
                "item_en":     str(row.get("item_en", "")),
                "value":       float(val),
                "updated_at":  datetime.utcnow(),
            })
    return records

def load_financials(symbol: str):
    finance = Finance(symbol=symbol, source="VCI")
    for report_type, method in [
        ("income_statement", finance.income_statement),
        ("balance_sheet",    finance.balance_sheet),
        ("cash_flow",        finance.cash_flow),
    ]:
        try:
            df      = method(period="year", lang="vi", dropna=True)
            records = wide_to_long(df, symbol, report_type)
            upsert_many(
                "financials",
                records,
                ["symbol", "report_type", "year", "item_id"]
            )
            log.info(f"  [{symbol}] {report_type}: {len(records)} records")
        except Exception as e:
            log.warning(f"  [{symbol}] {report_type}: {e}")
        time.sleep(0.5)


# ── 3. RATIOS ─────────────────────────────────────────────────────
def load_ratios(symbol: str):
    try:
        company  = Company(symbol=symbol, source="VCI")
        df       = company.ratio_summary()
        if df.empty:
            return

        df_year  = df[df["ratio_type"] == "RATIO_YEAR"].copy()
        meta_cols = {"symbol", "year", "quarter", "ratio_ttm_id", "ratio_type",
                     "organ_code", "year_report", "ratio_year_id"}
        ratio_cols = [c for c in df_year.columns if c not in meta_cols]

        records = []
        for _, row in df_year.iterrows():
            for col in ratio_cols:
                val = row[col]
                try:
                    if pd.isna(val):
                        continue
                except:
                    continue
                records.append({
                    "symbol":      symbol,
                    "item_id":     col,
                    "period_type": "year",
                    "year":        int(row["year"]),
                    "value":       float(val),
                    "updated_at":  datetime.utcnow(),
                })

        upsert_many("ratios", records, ["symbol", "item_id", "year"])
        log.info(f"  [{symbol}] ratios: {len(records)} records")

    except Exception as e:
        log.warning(f"  [{symbol}] ratios: {e}")


# ── 4. EVENTS & NEWS ──────────────────────────────────────────────
def load_events_news(symbol: str):
    company = Company(symbol=symbol, source="VCI")

    # Events — upsert theo id sự kiện
    try:
        df = company.events()
        if not df.empty:
            docs = df.to_dict("records")
            for d in docs:
                d["symbol"]     = symbol
                d["updated_at"] = datetime.utcnow()
            upsert_many("events", docs, ["symbol", "id"])
            log.info(f"  [{symbol}] events: {len(docs)} records")
    except Exception as e:
        log.warning(f"  [{symbol}] events: {e}")

    # News — upsert theo news_id
    try:
        df = company.news()
        if not df.empty:
            docs = df.to_dict("records")
            for d in docs:
                d["symbol"]     = symbol
                d["updated_at"] = datetime.utcnow()
            upsert_many("news", docs, ["symbol", "news_id"])
            log.info(f"  [{symbol}] news: {len(docs)} records")
    except Exception as e:
        log.warning(f"  [{symbol}] news: {e}")


# ── 5. TẠO INDEXES ───────────────────────────────────────────────
def create_indexes():
    db["financials"].create_index(
        [("symbol", 1), ("report_type", 1), ("year", -1), ("item_id", 1)],
        unique=True, name="financials_unique"
    )
    db["ratios"].create_index(
        [("symbol", 1), ("item_id", 1), ("year", -1)],
        unique=True, name="ratios_unique"
    )
    db["company_overview"].create_index("symbol",   unique=True)
    db["events"].create_index([("symbol", 1), ("id", 1)], unique=True)
    db["news"].create_index([("symbol", 1), ("news_id", 1)], unique=True)
    log.info("✓ Indexes created")


# ── 6. PIPELINE CHÍNH ────────────────────────────────────────────
def process_symbol(symbol: str):
    log.info(f"[{symbol}] bắt đầu...")
    load_company(symbol)
    load_financials(symbol)
    load_ratios(symbol)
    load_events_news(symbol)
    log.info(f"[{symbol}] hoàn tất")


def get_hose_symbols() -> list[str]:
    listing = Listing(source="VCI")
    df      = listing.symbols_by_exchange()
    return (
        df[(df["exchange"] == "HSX") & (df["type"] == "STOCK")]
        ["symbol"]
        .dropna()
        .unique()
        .tolist()
    )


def run(symbols: list[str] = None, resume_from: str = None):
    """
    resume_from: tiếp tục từ mã nào nếu bị gián đoạn.
    Ví dụ: run(resume_from="MWG")
    """
    create_indexes()
    symbols = symbols or get_hose_symbols()

    # Resume từ mã bị dừng giữa chừng
    if resume_from and resume_from in symbols:
        idx     = symbols.index(resume_from)
        symbols = symbols[idx:]
        log.info(f"Resume từ {resume_from} — còn {len(symbols)} mã")

    log.info(f"Tổng số mã cần crawl: {len(symbols)}")

    failed = []
    for i, sym in enumerate(symbols, 1):
        try:
            process_symbol(sym)
            log.info(f"Tiến độ: {i}/{len(symbols)}")
        except Exception as e:
            log.error(f"[{sym}] LỖI: {e}")
            failed.append(sym)
        time.sleep(DELAY)

    if failed:
        log.warning(f"Các mã bị lỗi: {failed}")
        log.warning("Chạy lại: run(symbols=failed)")


if __name__ == "__main__":
    # Test 5 mã trước
    # run(symbols=["HPG", "VCB", "FPT", "MWG", "TCB"])

    # Sau khi test ổn, crawl toàn HOSE:
    run()

    # Nếu bị gián đoạn giữa chừng, resume:
    # run(resume_from="MWG")