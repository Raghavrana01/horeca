from pydantic import BaseModel, ConfigDict

from app.models.zone import ZoneType


class ZoneCreate(BaseModel):
    hub_id: int
    name: str
    type: ZoneType
    boundary_data: dict = {}


class ZoneOut(ZoneCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
