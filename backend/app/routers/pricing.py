from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.pricing import PriceSheetCreate, PriceSheetOut
from app.services.pricing_service import create_price_sheet, get_active_price_sheet

router = APIRouter(prefix="/price-sheets", tags=["pricing"])


@router.post("", response_model=PriceSheetOut, status_code=201)
def create_price_sheet_endpoint(payload: PriceSheetCreate, db: Session = Depends(get_db)):
    sheet = create_price_sheet(db, **payload.model_dump())
    db.commit()
    db.refresh(sheet)
    return sheet


@router.get("/active", response_model=PriceSheetOut)
def get_active_price_sheet_endpoint(
    sku_id: int, zone_id: int, on_date: date | None = None, db: Session = Depends(get_db)
):
    sheet = get_active_price_sheet(db, sku_id=sku_id, zone_id=zone_id, on_date=on_date)
    if sheet is None:
        raise HTTPException(status_code=404, detail="No active price sheet for this sku/zone")
    return sheet
