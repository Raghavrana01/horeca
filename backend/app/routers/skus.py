from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.sku import SKU
from app.schemas.sku import SKUCreate, SKUOut

router = APIRouter(prefix="/skus", tags=["skus"])


@router.post("", response_model=SKUOut, status_code=201)
def create_sku(payload: SKUCreate, db: Session = Depends(get_db)) -> SKU:
    sku = SKU(**payload.model_dump())
    db.add(sku)
    db.commit()
    db.refresh(sku)
    return sku


@router.get("", response_model=list[SKUOut])
def list_skus(db: Session = Depends(get_db)) -> list[SKU]:
    return db.execute(select(SKU)).scalars().all()
