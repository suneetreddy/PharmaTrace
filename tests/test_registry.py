from datetime import date
import pytest
from database.models import Manufacturer, Medicine, Batch
from database.repository import Conflict


def test_empty_dashboard(service):
    assert service.dashboard()["attempts"] == 0


def test_manufacturer_create(service):
    assert service.create(Manufacturer, dict(code="M", name="Demo"))["name"] == "Demo"


def test_manufacturer_duplicate(service):
    service.create(Manufacturer, dict(code="M", name="Demo"))
    with pytest.raises(Conflict):
        service.create(Manufacturer, dict(code="M", name="Other"))


def test_manufacturer_update(service, registry):
    assert service.update(Manufacturer, registry[0]["id"], {"address": "New"})["address"] == "New"


def test_manufacturer_delete_referenced(service, registry):
    with pytest.raises(Conflict):
        service.remove(Manufacturer, registry[0]["id"])


def test_manufacturer_delete_unreferenced(service):
    row = service.create(Manufacturer, dict(code="M", name="Demo"))
    service.remove(Manufacturer, row["id"])
    assert service.list(Manufacturer) == []


def test_medicine_requires_manufacturer(service):
    with pytest.raises(LookupError):
        service.create(Medicine, dict(manufacturer_id=999, name="Demo"))


def test_medicine_search(service, registry):
    assert len(service.list(Medicine, "sample")) == 1
    assert not service.list(Medicine, "missing")


def test_medicine_update(service, registry):
    assert service.update_medicine(registry[1]["id"], {"name": "Updated"})["name"] == "Updated"


def test_medicine_delete_referenced(service, registry):
    with pytest.raises(Conflict):
        service.delete_medicine(registry[1]["id"])


def test_medicine_delete_unreferenced(service, registry):
    row = service.create(Medicine, dict(manufacturer_id=registry[0]["id"], name="Other"))
    service.delete_medicine(row["id"])
    with pytest.raises(LookupError):
        service.get(Medicine, row["id"])


def test_batch_duplicate(service, registry):
    values = dict(registry[2])
    values.pop("id")
    with pytest.raises(Conflict):
        service.create(Batch, values)


def test_batch_date_order(service, registry):
    with pytest.raises(ValueError):
        service.update(Batch, registry[2]["id"], {"expires": date(2010, 1, 1)})


def test_batch_quantity_constraint(service, registry):
    with pytest.raises(Conflict):
        service.update(Batch, registry[2]["id"], {"quantity": -1})


def test_batch_update(service, registry):
    assert service.update(Batch, registry[2]["id"], {"quantity": 25})["quantity"] == 25


def test_batch_delete(service, registry):
    service.remove(Batch, registry[2]["id"])
    assert not service.list(Batch)


def test_batch_requires_medicine(service):
    with pytest.raises(LookupError):
        service.create(Batch, dict(medicine_id=99, number="B", manufactured=date(2020, 1, 1), expires=date(2030, 1, 1)))
