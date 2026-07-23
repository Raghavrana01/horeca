from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.order import Order, OrderType
from app.schemas.order import OrderOut, ProcurementOrderCreate, RetailerOrderCreate
from app.services.inventory_service import InsufficientStockError
from app.services.order_service import (
    OrderLineInput,
    PricingNotFoundError,
    confirm_procurement_intake,
    create_procurement_order,
    create_retailer_order,
)

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/procurement", response_model=OrderOut, status_code=201)
def create_procurement_order_endpoint(payload: ProcurementOrderCreate, db: Session = Depends(get_db)):
    try:
        order = create_procurement_order(
            db,
            hub_id=payload.hub_id,
            farmer_id=payload.farmer_id,
            batch_id=payload.batch_id,
            lines=[OrderLineInput(sku_id=line.sku_id, qty=line.qty) for line in payload.lines],
        )
        db.commit()
    except (ValueError, PricingNotFoundError) as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.refresh(order)
    return order


@router.post("/procurement/{order_id}/confirm-intake", response_model=OrderOut)
def confirm_procurement_intake_endpoint(order_id: int, db: Session = Depends(get_db)):
    try:
        order = confirm_procurement_intake(db, order_id=order_id)
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.refresh(order)
    return order


@router.post("/retailer", response_model=OrderOut, status_code=201)
def create_retailer_order_endpoint(payload: RetailerOrderCreate, db: Session = Depends(get_db)):
    try:
        order = create_retailer_order(
            db,
            hub_id=payload.hub_id,
            retailer_id=payload.retailer_id,
            lines=[OrderLineInput(sku_id=line.sku_id, qty=line.qty) for line in payload.lines],
        )
        db.commit()
    except InsufficientStockError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (ValueError, PricingNotFoundError) as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.refresh(order)
    return order


@router.get("", response_model=list[OrderOut])
def list_orders(
    order_type: OrderType | None = None, hub_id: int | None = None, db: Session = Depends(get_db)
):
    stmt = select(Order)
    if order_type is not None:
        stmt = stmt.where(Order.order_type == order_type)
    if hub_id is not None:
        stmt = stmt.where(Order.hub_id == hub_id)
    return db.execute(stmt.order_by(Order.created_at.desc())).scalars().all()


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return order
