from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.inventory import InventoryLedger, TxnType


class InsufficientStockError(Exception):
    pass


def record_txn(
    db: Session,
    *,
    hub_id: int,
    sku_id: int,
    batch_id: str,
    qty: Decimal,
    txn_type: TxnType,
    order_id: int | None,
) -> InventoryLedger:
    entry = InventoryLedger(
        hub_id=hub_id,
        sku_id=sku_id,
        batch_id=batch_id,
        qty=qty,
        txn_type=txn_type,
        order_id=order_id,
    )
    db.add(entry)
    db.flush()
    return entry


def get_stock(db: Session, *, hub_id: int, sku_id: int) -> Decimal:
    """Total available stock for a hub+sku across all batches."""
    stmt = select(
        func.coalesce(func.sum(InventoryLedger.qty).filter(InventoryLedger.txn_type == TxnType.IN), 0)
        - func.coalesce(func.sum(InventoryLedger.qty).filter(InventoryLedger.txn_type == TxnType.OUT), 0)
    ).where(InventoryLedger.hub_id == hub_id, InventoryLedger.sku_id == sku_id)
    return db.execute(stmt).scalar_one()


@dataclass
class BatchStock:
    batch_id: str
    qty_available: Decimal
    first_in_id: int  # lowest ledger row id for an IN txn of this batch — insertion order,
    # since multiple ledger rows written in the same DB transaction can share an identical
    # now() timestamp and can't be ordered by time alone.


def _batch_stock_fifo(db: Session, *, hub_id: int, sku_id: int) -> list[BatchStock]:
    stmt = (
        select(
            InventoryLedger.batch_id,
            (
                func.coalesce(func.sum(InventoryLedger.qty).filter(InventoryLedger.txn_type == TxnType.IN), 0)
                - func.coalesce(func.sum(InventoryLedger.qty).filter(InventoryLedger.txn_type == TxnType.OUT), 0)
            ).label("qty_available"),
            func.min(InventoryLedger.id).filter(InventoryLedger.txn_type == TxnType.IN).label("first_in_id"),
        )
        .where(InventoryLedger.hub_id == hub_id, InventoryLedger.sku_id == sku_id)
        .group_by(InventoryLedger.batch_id)
        .having(
            (
                func.coalesce(func.sum(InventoryLedger.qty).filter(InventoryLedger.txn_type == TxnType.IN), 0)
                - func.coalesce(func.sum(InventoryLedger.qty).filter(InventoryLedger.txn_type == TxnType.OUT), 0)
            )
            > 0
        )
        .order_by("first_in_id")
    )
    return [BatchStock(*row) for row in db.execute(stmt).all()]


def debit_fifo(
    db: Session, *, hub_id: int, sku_id: int, qty: Decimal, order_id: int
) -> list[InventoryLedger]:
    """Debit `qty` of a sku from a hub's oldest batches first, splitting across batches as needed.

    Raises InsufficientStockError without writing anything if total stock can't cover the request.
    """
    batches = _batch_stock_fifo(db, hub_id=hub_id, sku_id=sku_id)
    total_available = sum((b.qty_available for b in batches), Decimal(0))
    if total_available < qty:
        raise InsufficientStockError(
            f"Requested {qty} of sku {sku_id} at hub {hub_id}, only {total_available} available"
        )

    remaining = qty
    entries: list[InventoryLedger] = []
    for batch in batches:
        if remaining <= 0:
            break
        take = min(batch.qty_available, remaining)
        entries.append(
            record_txn(
                db,
                hub_id=hub_id,
                sku_id=sku_id,
                batch_id=batch.batch_id,
                qty=take,
                txn_type=TxnType.OUT,
                order_id=order_id,
            )
        )
        remaining -= take
    return entries
