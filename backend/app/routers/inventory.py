from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.inventory import StockOut
from app.services.inventory_service import get_stock

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.get("/stock", response_model=StockOut)
def get_stock_endpoint(hub_id: int, sku_id: int, db: Session = Depends(get_db)):
    qty = get_stock(db, hub_id=hub_id, sku_id=sku_id)
    return StockOut(hub_id=hub_id, sku_id=sku_id, qty_available=qty)
