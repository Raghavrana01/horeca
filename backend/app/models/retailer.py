import enum

from sqlalchemy import Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class RetailerType(str, enum.Enum):
    VEGETABLE = "vegetable"
    HORECA = "horeca"


class Retailer(Base):
    __tablename__ = "retailers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    type: Mapped[RetailerType] = mapped_column(Enum(RetailerType, name="retailer_type"), nullable=False)
    zone_id: Mapped[int] = mapped_column(ForeignKey("zones.id"), nullable=False)
    hub_id: Mapped[int] = mapped_column(ForeignKey("hubs.id"), nullable=False)
    credit_terms: Mapped[str | None] = mapped_column(String(255), nullable=True)
