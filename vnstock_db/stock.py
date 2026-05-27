from .modules.company import Company
from .modules.financials import Financials
from .modules.ratios import Ratios
from .modules.events import Events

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
        self.company    = Company(symbol)
        self.financials = Financials(symbol)
        self.ratios     = Ratios(symbol)
        self.events     = Events(symbol)

    def __repr__(self):
        return f"Stock('{self.symbol}')"
