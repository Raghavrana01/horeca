from pydantic import BaseModel, ConfigDict


class HubCreate(BaseModel):
    name: str
    location: str
    capacity: int


class HubOut(HubCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
