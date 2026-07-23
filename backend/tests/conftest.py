import os

os.environ["DATABASE_URL"] = "postgresql+psycopg://vif:vif@localhost:5432/vif_marketplace_test"

import pytest
from sqlalchemy.orm import Session

from app import models  # noqa: F401  (populates Base.metadata)
from app.database import Base, engine


@pytest.fixture(scope="session", autouse=True)
def _create_schema():
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture()
def db():
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture()
def hub(db):
    from app.models.hub import Hub

    h = Hub(name="VIF Ghaziabad Hub", location="Ghaziabad, UP", capacity=10000)
    db.add(h)
    db.flush()
    return h


@pytest.fixture()
def zone(db, hub):
    from app.models.zone import Zone, ZoneType

    z = Zone(hub_id=hub.id, name="Zone A", type=ZoneType.DISTRIBUTION, boundary_data={"max_distance_km": 25})
    db.add(z)
    db.flush()
    return z


@pytest.fixture()
def sku(db):
    from app.models.sku import SKU

    s = SKU(produce_type="Tomato", unit="kg", grade="A")
    db.add(s)
    db.flush()
    return s


@pytest.fixture()
def farmer(db, zone):
    from app.models.farmer import Farmer

    f = Farmer(name="Ram Singh", phone="9999900001", zone_id=zone.id)
    db.add(f)
    db.flush()
    return f


@pytest.fixture()
def retailer(db, zone, hub):
    from app.models.retailer import Retailer, RetailerType

    r = Retailer(name="Sharma Vegetables", type=RetailerType.VEGETABLE, zone_id=zone.id, hub_id=hub.id)
    db.add(r)
    db.flush()
    return r
