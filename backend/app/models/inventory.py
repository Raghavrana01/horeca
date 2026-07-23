import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TxnType(str, enum.Enum):
    IN = "in"
    OUT = "out"


class InventoryLedger(Base):
    """Append-only ledger. Hub stock for a (hub, sku, batch) is the sum of its rows —
    stock is never mutated directly."""

    __tablename__ = "inventory_ledger"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hub_id: Mapped[int] = mapped_column(ForeignKey("hubs.id"), nullable=False)
    sku_id: Mapped[int] = mapped_column(ForeignKey("skus.id"), nullable=False)
    batch_id: Mapped[str] = mapped_column(String(64), nullable=False)
    qty: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    txn_type: Mapped[TxnType] = mapped_column(Enum(TxnType, name="txn_type"), nullable=False)
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
