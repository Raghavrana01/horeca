from decimal import Decimal

from pydantic import BaseModel


class StockOut(BaseModel):
    hub_id: int
    sku_id: int
    qty_available: Decimal
