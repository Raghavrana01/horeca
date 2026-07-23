from pydantic import BaseModel, ConfigDict


class SKUCreate(BaseModel):
    produce_type: str
    unit: str
    grade: str


class SKUOut(SKUCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
