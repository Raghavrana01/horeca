from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.zone import Zone
from app.schemas.zone import ZoneCreate, ZoneOut

router = APIRouter(prefix="/zones", tags=["zones"])


@router.post("", response_model=ZoneOut, status_code=201)
def create_zone(payload: ZoneCreate, db: Session = Depends(get_db)) -> Zone:
    zone = Zone(**payload.model_dump())
    db.add(zone)
    db.commit()
    db.refresh(zone)
    return zone


@router.get("", response_model=list[ZoneOut])
def list_zones(hub_id: int | None = None, db: Session = Depends(get_db)) -> list[Zone]:
    stmt = select(Zone)
    if hub_id is not None:
        stmt = stmt.where(Zone.hub_id == hub_id)
    return db.execute(stmt).scalars().all()
