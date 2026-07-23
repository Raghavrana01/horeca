from pydantic import BaseModel, ConfigDict


class FarmerCreate(BaseModel):
    name: str
    phone: str
    zone_id: int


class FarmerOut(FarmerCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
