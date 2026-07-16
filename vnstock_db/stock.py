from .modules.company import Company
from .modules.financials import Financials
from .modules.ratios import Ratios
from .modules.events import Events
from .modules.price_history import PriceHistory

class Stock:
    """
    Entry point chính của thư viện.

    Ví dụ:
        import vnstock_db
        vnstock_db.connect("mongodb+srv://...")

        stock = vnstock_db.Stock("HPG")
        stock.company.overview()
        stock.financials.income_statement(years=[2023, 2024])
        stock.ratios.get(items=["roe", "roa"])
        stock.events.get(event_types=["DIV"])
    """

    def __init__(self, symbol: str):
        self.symbol = symbol.upper()
        self._company = None
        self._financials = None
        self._ratios = None
        self._events = None
        self._price_history = PriceHistory(symbol)

    @property
    def company(self) -> Company:
        if self._company is None:
            self._company = Company(self.symbol)
        return self._company

    @property
    def financials(self) -> Financials:
        if self._financials is None:
            self._financials = Financials(self.symbol)
        return self._financials

    @property
    def ratios(self) -> Ratios:
        if self._ratios is None:
            self._ratios = Ratios(self.symbol)
        return self._ratios

    @property
    def events(self) -> Events:
        if self._events is None:
            self._events = Events(self.symbol)
        return self._events

    def history(
        self,
        start: str | None = None,
        end: str | None = None,
        limit: int | None = None,
        interval: str = "1D",
    ):
        """Lấy lịch sử giá cổ phiếu thông qua provider CafeF."""
        return self._price_history.history(
            start=start,
            end=end,
            limit=limit,
            interval=interval,
        )

    def __repr__(self):
        return f"Stock('{self.symbol}')"
