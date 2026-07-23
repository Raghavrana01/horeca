import enum

from sqlalchemy import Enum, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ZoneType(str, enum.Enum):
    PROCUREMENT = "procurement"
    DISTRIBUTION = "distribution"


class Zone(Base):
    __tablename__ = "zones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hub_id: Mapped[int] = mapped_column(ForeignKey("hubs.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    type: Mapped[ZoneType] = mapped_column(Enum(ZoneType, name="zone_type"), nullable=False)
    # Flexible on purpose: max transport distance/cost, or a geo boundary — not a fixed
    # administrative boundary. Shape is decided by ops, not schema.
    boundary_data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    hub: Mapped["Hub"] = relationship(back_populates="zones")
