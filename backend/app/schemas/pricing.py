from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class PriceSheetCreate(BaseModel):
    sku_id: int
    zone_id: int
    procurement_price: Decimal
    storage_price: Decimal
    transport_price: Decimal
    vif_margin: Decimal
    retailer_margin_pct: Decimal
    effective_from: date = date.today()


class PriceSheetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku_id: int
    zone_id: int
    procurement_price: Decimal
    storage_price: Decimal
    transport_price: Decimal
    vif_margin: Decimal
    mrp: Decimal
    retailer_margin_pct: Decimal
    retailer_price: Decimal
    effective_from: date
    effective_to: date | None
