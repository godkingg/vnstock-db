import logging

import pandas as pd

from vnstock_db import Stock

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)


def test_short_range():
    print("\n===== TEST 3 MONTHS =====")
    df = Stock("FPT").history(start="2025-10-01", end="2025-12-31", interval="1D")
    print("Shape:", df.shape)
    print("\nHEAD\n", df.head())
    print("\nTAIL\n", df.tail())
    print("\nRange:", df.index.min(), "→", df.index.max())
    assert df.shape[0] > 0,                                        "FAIL: DataFrame rỗng"
    assert df.index.min() >= pd.Timestamp("2025-10-01"),           "FAIL: index min sai"
    assert df.index.max() <= pd.Timestamp("2025-12-31"),           "FAIL: index max sai"
    print("PASS ✓")


def test_long_range():
    print("\n===== TEST 2020-2025 =====")
    df = Stock("FPT").history(start="2020-01-01", end="2025-12-31", interval="1D")
    print("Shape:", df.shape)
    print("\nHEAD\n", df.head())
    print("\nTAIL\n", df.tail())
    print("\nRange:", df.index.min(), "→", df.index.max())
    assert df.shape[0] > 1000, f"FAIL: chỉ có {df.shape[0]} hàng"
    assert df.index.min() >= pd.Timestamp("2020-01-01"),           "FAIL: index min sai"
    assert df.index.max() <= pd.Timestamp("2025-12-31"),           "FAIL: index max sai"
    print("PASS ✓")


def test_limit():
    print("\n===== TEST LIMIT =====")
    df = Stock("FPT").history(limit=20)
    print("Shape:", df.shape)
    print(df)
    assert df.shape[0] == 20, f"FAIL: kỳ vọng 20 hàng, nhận {df.shape[0]}"
    print("PASS ✓")


def test_weekly_resample():
    print("\n===== TEST INTERVAL 1W =====")
    df = Stock("FPT").history(start="2025-01-01", end="2025-12-31", interval="1W")
    print("Shape:", df.shape)
    print(df.head())
    # CafeF drop các tuần thiếu data (Open=0) → số tuần thực tế thấp hơn 52
    assert 20 <= df.shape[0] <= 55, f"FAIL: {df.shape[0]} tuần"
    print("PASS ✓")


if __name__ == "__main__":
    test_short_range()
    test_long_range()
    test_limit()
    test_weekly_resample()