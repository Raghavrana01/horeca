from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.farmer import Farmer
from app.schemas.farmer import FarmerCreate, FarmerOut

router = APIRouter(prefix="/farmers", tags=["farmers"])


@router.post("", response_model=FarmerOut, status_code=201)
def create_farmer(payload: FarmerCreate, db: Session = Depends(get_db)) -> Farmer:
    farmer = Farmer(**payload.model_dump())
    db.add(farmer)
    db.commit()
    db.refresh(farmer)
    return farmer


@router.get("", response_model=list[FarmerOut])
def list_farmers(zone_id: int | None = None, db: Session = Depends(get_db)) -> list[Farmer]:
    stmt = select(Farmer)
    if zone_id is not None:
        stmt = stmt.where(Farmer.zone_id == zone_id)
    return db.execute(stmt).scalars().all()
