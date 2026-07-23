from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.pricing import PriceSheet


def get_active_price_sheet(db: Session, sku_id: int, zone_id: int, on_date: date | None = None) -> PriceSheet | None:
    on_date = on_date or date.today()
    stmt = (
        select(PriceSheet)
        .where(
            PriceSheet.sku_id == sku_id,
            PriceSheet.zone_id == zone_id,
            PriceSheet.effective_from <= on_date,
        )
        .where((PriceSheet.effective_to.is_(None)) | (PriceSheet.effective_to > on_date))
        .order_by(PriceSheet.effective_from.desc())
    )
    return db.execute(stmt).scalars().first()


def create_price_sheet(
    db: Session,
    *,
    sku_id: int,
    zone_id: int,
    procurement_price: Decimal,
    storage_price: Decimal,
    transport_price: Decimal,
    vif_margin: Decimal,
    retailer_margin_pct: Decimal,
    effective_from: date,
) -> PriceSheet:
    """Close out any currently-active price sheet for this (sku, zone) and insert the new version."""
    current = get_active_price_sheet(db, sku_id, zone_id, on_date=effective_from)
    if current is not None and current.effective_from < effective_from:
        current.effective_to = effective_from

    mrp = procurement_price + storage_price + transport_price + vif_margin
    retailer_price = mrp * (Decimal(1) - retailer_margin_pct / Decimal(100))

    sheet = PriceSheet(
        sku_id=sku_id,
        zone_id=zone_id,
        procurement_price=procurement_price,
        storage_price=storage_price,
        transport_price=transport_price,
        vif_margin=vif_margin,
        mrp=mrp,
        retailer_margin_pct=retailer_margin_pct,
        retailer_price=retailer_price,
        effective_from=effective_from,
        effective_to=None,
    )
    db.add(sheet)
    db.flush()
    return sheet
