from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.farmer import Farmer
from app.models.inventory import TxnType
from app.models.order import Order, OrderLine, OrderStatus, OrderType
from app.models.retailer import Retailer
from app.services import inventory_service
from app.services.pricing_service import get_active_price_sheet


class PricingNotFoundError(Exception):
    pass


@dataclass
class OrderLineInput:
    sku_id: int
    qty: Decimal


def create_procurement_order(
    db: Session, *, hub_id: int, farmer_id: int, batch_id: str, lines: list[OrderLineInput]
) -> Order:
    """Phase 1: farmer offers produce. Order is recorded as PENDING; inventory is credited
    separately by confirm_procurement_intake once the produce has been quality-graded."""
    farmer = db.get(Farmer, farmer_id)
    if farmer is None:
        raise ValueError(f"Farmer {farmer_id} not found")

    order = Order(order_type=OrderType.B2B_PROCUREMENT, hub_id=hub_id, farmer_id=farmer_id, status=OrderStatus.PENDING)
    for line in lines:
        sheet = get_active_price_sheet(db, sku_id=line.sku_id, zone_id=farmer.zone_id)
        if sheet is None:
            raise PricingNotFoundError(f"No active price sheet for sku {line.sku_id} in zone {farmer.zone_id}")
        order.lines.append(
            OrderLine(sku_id=line.sku_id, qty=line.qty, unit_price=sheet.procurement_price, batch_id=batch_id)
        )

    db.add(order)
    db.flush()
    return order


def confirm_procurement_intake(db: Session, *, order_id: int) -> Order:
    """Quality-graded intake: credits hub inventory for a pending procurement order."""
    order = db.get(Order, order_id)
    if order is None:
        raise ValueError(f"Order {order_id} not found")
    if order.order_type != OrderType.B2B_PROCUREMENT:
        raise ValueError(f"Order {order_id} is not a procurement order")
    if order.status != OrderStatus.PENDING:
        raise ValueError(f"Order {order_id} is not pending (status={order.status})")

    for line in order.lines:
        inventory_service.record_txn(
            db,
            hub_id=order.hub_id,
            sku_id=line.sku_id,
            batch_id=line.batch_id,
            qty=line.qty,
            txn_type=TxnType.IN,
            order_id=order.id,
        )
    order.status = OrderStatus.FULFILLED
    db.flush()
    return order


def create_retailer_order(db: Session, *, hub_id: int, retailer_id: int, lines: list[OrderLineInput]) -> Order:
    """Phase 2: retailer buys against live hub inventory. Inventory is debited immediately
    (FIFO across batches) and the order enters fulfillment."""
    retailer = db.get(Retailer, retailer_id)
    if retailer is None:
        raise ValueError(f"Retailer {retailer_id} not found")

    order = Order(order_type=OrderType.B2B_RETAILER, hub_id=hub_id, retailer_id=retailer_id, status=OrderStatus.CONFIRMED)
    for line in lines:
        sheet = get_active_price_sheet(db, sku_id=line.sku_id, zone_id=retailer.zone_id)
        if sheet is None:
            raise PricingNotFoundError(f"No active price sheet for sku {line.sku_id} in zone {retailer.zone_id}")
        order.lines.append(OrderLine(sku_id=line.sku_id, qty=line.qty, unit_price=sheet.retailer_price))

    db.add(order)
    db.flush()  # assigns order.id, needed for the ledger rows below

    for line in order.lines:
        inventory_service.debit_fifo(db, hub_id=hub_id, sku_id=line.sku_id, qty=line.qty, order_id=order.id)

    db.flush()
    return order
