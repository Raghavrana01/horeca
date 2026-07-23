from datetime import date, timedelta
from decimal import Decimal

from app.services.pricing_service import create_price_sheet, get_active_price_sheet


def test_mrp_and_retailer_price_calc(db, sku, zone):
    sheet = create_price_sheet(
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

    assert sheet.mrp == Decimal("30.00")  # 20 + 2 + 3 + 5
    assert sheet.retailer_price == Decimal("27.00")  # 30 * (1 - 10/100)


def test_get_active_price_sheet_respects_effective_dates(db, sku, zone):
    today = date.today()
    yesterday = today - timedelta(days=1)

    create_price_sheet(
        db,
        sku_id=sku.id,
        zone_id=zone.id,
        procurement_price=Decimal("20.00"),
        storage_price=Decimal("2.00"),
        transport_price=Decimal("3.00"),
        vif_margin=Decimal("5.00"),
        retailer_margin_pct=Decimal("10.00"),
        effective_from=yesterday,
    )
    new_sheet = create_price_sheet(
        db,
        sku_id=sku.id,
        zone_id=zone.id,
        procurement_price=Decimal("22.00"),
        storage_price=Decimal("2.00"),
        transport_price=Decimal("3.00"),
        vif_margin=Decimal("5.00"),
        retailer_margin_pct=Decimal("10.00"),
        effective_from=today,
    )

    active = get_active_price_sheet(db, sku_id=sku.id, zone_id=zone.id, on_date=today)
    assert active.id == new_sheet.id
    assert active.procurement_price == Decimal("22.00")

    historical = get_active_price_sheet(db, sku_id=sku.id, zone_id=zone.id, on_date=yesterday)
    assert historical.procurement_price == Decimal("20.00")
    assert historical.effective_to == today  # closed out by the new version


def test_no_active_price_sheet_returns_none(db, sku, zone):
    assert get_active_price_sheet(db, sku_id=sku.id, zone_id=zone.id) is None
