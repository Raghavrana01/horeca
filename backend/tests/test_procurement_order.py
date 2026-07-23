from datetime import date
from decimal import Decimal

import pytest

from app.models.order import OrderStatus, OrderType
from app.services import inventory_service
from app.services.order_service import OrderLineInput, confirm_procurement_intake, create_procurement_order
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


def test_procurement_order_starts_pending_with_no_inventory(db, hub, farmer, priced_sku):
    order = create_procurement_order(
        db,
        hub_id=hub.id,
        farmer_id=farmer.id,
        batch_id="BATCH-001",
        lines=[OrderLineInput(sku_id=priced_sku.id, qty=Decimal("100"))],
    )

    assert order.order_type == OrderType.B2B_PROCUREMENT
    assert order.status == OrderStatus.PENDING
    assert order.lines[0].unit_price == Decimal("20.00")  # procurement_price at farmer's zone
    assert inventory_service.get_stock(db, hub_id=hub.id, sku_id=priced_sku.id) == 0


def test_confirming_intake_credits_inventory_and_fulfills_order(db, hub, farmer, priced_sku):
    order = create_procurement_order(
        db,
        hub_id=hub.id,
        farmer_id=farmer.id,
        batch_id="BATCH-001",
        lines=[OrderLineInput(sku_id=priced_sku.id, qty=Decimal("100"))],
    )

    confirmed = confirm_procurement_intake(db, order_id=order.id)

    assert confirmed.status == OrderStatus.FULFILLED
    assert inventory_service.get_stock(db, hub_id=hub.id, sku_id=priced_sku.id) == Decimal("100")


def test_cannot_confirm_intake_twice(db, hub, farmer, priced_sku):
    order = create_procurement_order(
        db,
        hub_id=hub.id,
        farmer_id=farmer.id,
        batch_id="BATCH-001",
        lines=[OrderLineInput(sku_id=priced_sku.id, qty=Decimal("100"))],
    )
    confirm_procurement_intake(db, order_id=order.id)

    with pytest.raises(ValueError, match="not pending"):
        confirm_procurement_intake(db, order_id=order.id)
