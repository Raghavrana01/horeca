from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.models.order import OrderStatus, OrderType


class OrderLineIn(BaseModel):
    sku_id: int
    qty: Decimal


class OrderLineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sku_id: int
    qty: Decimal
    unit_price: Decimal
    batch_id: str | None


class ProcurementOrderCreate(BaseModel):
    hub_id: int
    farmer_id: int
    batch_id: str
    lines: list[OrderLineIn]


class RetailerOrderCreate(BaseModel):
    hub_id: int
    retailer_id: int
    lines: list[OrderLineIn]


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_type: OrderType
    hub_id: int
    farmer_id: int | None
    retailer_id: int | None
    status: OrderStatus
    created_at: datetime
    lines: list[OrderLineOut]
