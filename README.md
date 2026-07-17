# vnstock-db

Thư viện Python để truy vấn dữ liệu chứng khoán Việt Nam từ MongoDB.

## Cài đặt

```bash
pip install vnstock-db
```

## Sử dụng

### Kết nối MongoDB

```python
import vnstock_db

# Kết nối tới MongoDB
vnstock_db.connect("mongodb+srv://username:password@host/")
```

### Lấy thông tin công ty

```python
from vnstock_db import Stock

stock = Stock("HPG")

# Thông tin tổng quan
overview = stock.company.overview()

# Cổ đông lớn
shareholders = stock.company.shareholders(top_n=10)

# Công ty con & liên kết
subsidiaries = stock.company.subsidiaries()
```

### Báo cáo tài chính

```python
# Báo cáo kết quả hoạt động kinh doanh
income = stock.financials.income_statement(years=[2023, 2024])

# Bảng cân đối kế toán
balance = stock.financials.balance_sheet()

# Báo cáo lưu chuyển tiền tệ
cashflow = stock.financials.cash_flow()

# So sánh giữa nhiều mã
from vnstock_db import Financials
comparison = Financials.compare(
    ["HPG", "HSG", "NKG"],
    "income_statement",
    "gross_profit",
    years=[2023, 2024]
)
```

### Chỉ số tài chính

```python
# Lấy chỉ số tài chính
ratios = stock.ratios.get(items=["roe", "roa", "eps"])
ratios = stock.ratios.get(years=[2023, 2024, 2025])

# Xếp hạng các mã
from vnstock_db import Ratios
top_roe = Ratios.rank("roe", 2024, top_n=20)
```

### Sự kiện công ty

```python
# Lấy sự kiện
divs = stock.events.get(event_types=["DIV"])  # Cổ tức
meetings = stock.events.get(event_types=["AGME"])  # ĐHĐCĐ
events = stock.events.get(from_date="2025-01-01", to_date="2025-12-31")

# Tin tức
news = stock.events.news(limit=20)
```

### Price History

```python
from vnstock_db import Stock

stock = Stock("FPT")

# Lấy theo khoảng thời gian
df = stock.history(start="2024-01-01", end="2024-12-31")

# Lấy N phiên gần nhất
df = stock.history(limit=200)

# Resample theo khung thời gian
# interval: "1D" (ngày), "1W" (tuần), "1M" (tháng), "1Y" (năm)
df = stock.history(start="2024-01-01", end="2024-12-31", interval="1W")
```

## Cấu trúc dữ liệu MongoDB

### Collections

- **financials**: Báo cáo tài chính (income_statement, balance_sheet, cash_flow)
- **ratios**: Chỉ số tài chính (ROE, ROA, EPS, ...)
- **company_overview**: Thông tin tổng quan công ty
- **company_shareholders**: Danh sách cổ đông lớn
- **company_subsidiaries**: Công ty con & liên kết
- **events**: Sự kiện công ty (cổ tức, ĐHĐCĐ, ...)
- **news**: Tin tức công ty

## Yêu cầu

- Python >= 3.10
- pymongo >= 4.0
- pandas >= 2.0

## Giấy phép

MIT
