from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.retailer import Retailer
from app.schemas.retailer import RetailerCreate, RetailerOut

router = APIRouter(prefix="/retailers", tags=["retailers"])


@router.post("", response_model=RetailerOut, status_code=201)
def create_retailer(payload: RetailerCreate, db: Session = Depends(get_db)) -> Retailer:
    retailer = Retailer(**payload.model_dump())
    db.add(retailer)
    db.commit()
    db.refresh(retailer)
    return retailer


@router.get("", response_model=list[RetailerOut])
def list_retailers(hub_id: int | None = None, db: Session = Depends(get_db)) -> list[Retailer]:
    stmt = select(Retailer)
    if hub_id is not None:
        stmt = stmt.where(Retailer.hub_id == hub_id)
    return db.execute(stmt).scalars().all()
