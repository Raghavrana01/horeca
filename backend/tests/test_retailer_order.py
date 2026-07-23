from datetime import date
from decimal import Decimal

import pytest

from app.models.order import OrderStatus, OrderType
from app.services import inventory_service
from app.services.inventory_service import InsufficientStockError
from app.services.order_service import (
    OrderLineInput,
    confirm_procurement_intake,
    create_procurement_order,
    create_retailer_order,
)
from app.services.pricing_service import create_price_sheet


@pytest.fixture()
def priced_sku(db, sku, zone):
    create_price_sheet(
        db,
        sku_id=sku.id,
        zone_id=zone.id,
        procurement_price=Decimal("20.00"),
        storage_price=Decimal("2.00"),
        transport_price=Decimal("3.00"),
        vif_margin=Decimal("5.00"),
        retailer_margin_pct=Decimal("10.00"),
        effective_from=date.today(),
    )
    return sku


def _stock_in(db, hub, farmer, priced_sku, qty, batch_id):
    order = create_procurement_order(
        db, hub_id=hub.id, farmer_id=farmer.id, batch_id=batch_id, lines=[OrderLineInput(sku_id=priced_sku.id, qty=qty)]
    )
    confirm_procurement_intake(db, order_id=order.id)


def test_retailer_order_debits_inventory_at_retailer_price(db, hub, farmer, retailer, priced_sku):
    _stock_in(db, hub, farmer, priced_sku, Decimal("100"), "BATCH-001")

    order = create_retailer_order(
        db, hub_id=hub.id, retailer_id=retailer.id, lines=[OrderLineInput(sku_id=priced_sku.id, qty=Decimal("30"))]
    )

    assert order.order_type == OrderType.B2B_RETAILER
    assert order.status == OrderStatus.CONFIRMED
    assert order.lines[0].unit_price == Decimal("27.00")  # mrp 30 * (1 - 10%)
    assert inventory_service.get_stock(db, hub_id=hub.id, sku_id=priced_sku.id) == Decimal("70")


def test_retailer_order_rejected_when_stock_insufficient(db, hub, farmer, retailer, priced_sku):
    _stock_in(db, hub, farmer, priced_sku, Decimal("10"), "BATCH-001")

    with pytest.raises(InsufficientStockError):
        create_retailer_order(
            db, hub_id=hub.id, retailer_id=retailer.id, lines=[OrderLineInput(sku_id=priced_sku.id, qty=Decimal("50"))]
        )

    # stock must be untouched — the check happens before any ledger writes
    assert inventory_service.get_stock(db, hub_id=hub.id, sku_id=priced_sku.id) == Decimal("10")


def test_retailer_order_consumes_oldest_batch_first(db, hub, farmer, retailer, priced_sku):
    _stock_in(db, hub, farmer, priced_sku, Decimal("10"), "BATCH-OLD")
    _stock_in(db, hub, farmer, priced_sku, Decimal("50"), "BATCH-NEW")

    create_retailer_order(
        db, hub_id=hub.id, retailer_id=retailer.id, lines=[OrderLineInput(sku_id=priced_sku.id, qty=Decimal("15"))]
    )

    from app.models.inventory import InventoryLedger, TxnType

    out_rows = (
        db.query(InventoryLedger)
        .filter(InventoryLedger.hub_id == hub.id, InventoryLedger.txn_type == TxnType.OUT)
        .all()
    )
    by_batch = {row.batch_id: row.qty for row in out_rows}
    assert by_batch["BATCH-OLD"] == Decimal("10")  # fully drained first
    assert by_batch["BATCH-NEW"] == Decimal("5")  # remainder from the newer batch
