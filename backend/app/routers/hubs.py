from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.hub import Hub
from app.schemas.hub import HubCreate, HubOut

router = APIRouter(prefix="/hubs", tags=["hubs"])


@router.post("", response_model=HubOut, status_code=201)
def create_hub(payload: HubCreate, db: Session = Depends(get_db)) -> Hub:
    hub = Hub(**payload.model_dump())
    db.add(hub)
    db.commit()
    db.refresh(hub)
    return hub


@router.get("", response_model=list[HubOut])
def list_hubs(db: Session = Depends(get_db)) -> list[Hub]:
    return db.execute(select(Hub)).scalars().all()
