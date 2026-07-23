from pydantic import BaseModel, ConfigDict

from app.models.retailer import RetailerType


class RetailerCreate(BaseModel):
    name: str
    type: RetailerType
    zone_id: int
    hub_id: int
    credit_terms: str | None = None


class RetailerOut(RetailerCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
