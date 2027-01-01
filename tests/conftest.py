import pytest
from sqlalchemy.orm import sessionmaker
from database.connection import make_engine, initialize
from app.services import Services
from database.models import Manufacturer, Medicine, Batch
from datetime import date


@pytest.fixture
def factory(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    initialize(engine)
    yield sessionmaker(engine, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def service(factory):
    return Services(factory)


@pytest.fixture
def registry(service):
    maker = service.create(Manufacturer, {"code": "T1", "name": "Test Labs"})
    med = service.create(Medicine, {"manufacturer_id": maker["id"], "name": "Test Sample"})
    batch = service.create(Batch, {"medicine_id": med["id"], "number": "B1", "manufactured": date(2020, 1, 1),
                                 "expires": date(2090, 1, 1), "quantity": 10})
    return maker, med, batch
