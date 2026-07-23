from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class PriceSheet(Base):
    """One priced version of a SKU in a zone, valid for [effective_from, effective_to).

    Rows are never overwritten — a price change inserts a new row and closes out
    the previous one's effective_to, preserving history for margin analysis.
    """

    __tablename__ = "price_sheets"
    __table_args__ = (UniqueConstraint("sku_id", "zone_id", "effective_from", name="uq_price_sheet_version"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sku_id: Mapped[int] = mapped_column(ForeignKey("skus.id"), nullable=False)
    zone_id: Mapped[int] = mapped_column(ForeignKey("zones.id"), nullable=False)

    procurement_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    storage_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    transport_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    vif_margin: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    # mrp = procurement_price + storage_price + transport_price + vif_margin
    mrp: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)

    # Model B: retailer pays mrp minus this trade discount.
    retailer_margin_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    # retailer_price = mrp * (1 - retailer_margin_pct / 100)
    retailer_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)

    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
