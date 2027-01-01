from datetime import date
from io import BytesIO
import json
import pytest
from PIL import Image
from core.verification import verify, persist
from database.models import Verification, Finding
from database.repository import transaction


@pytest.fixture
def inputs():
    return dict(medicine="Test Sample", manufacturer="Test Labs", batch="B1",
                manufactured=date(2020, 1, 1), expires=date(2090, 1, 1), packaging=True, today=date(2025, 1, 1))


@pytest.mark.parametrize("changes,outcome,code", [
    ({}, "Registry match", "REGISTRY_MATCH"),
    ({"medicine": "Other"}, "Suspicious inconsistencies", "UNKNOWN_MEDICINE"),
    ({"manufacturer": "Other"}, "Suspicious inconsistencies", "MANUFACTURER_MISMATCH"),
    ({"batch": "Other"}, "Suspicious inconsistencies", "UNKNOWN_BATCH"),
    ({"manufactured": date(2030, 1, 1)}, "Suspicious inconsistencies", "FUTURE_MANUFACTURE"),
    ({"expires": date(2019, 1, 1)}, "Suspicious inconsistencies", "INVALID_EXPIRY"),
    ({"expires": date(2021, 1, 1)}, "Suspicious inconsistencies", "EXPIRY_MISMATCH"),
])
def test_rules(factory, registry, inputs, changes, outcome, code):
    with factory() as s:
        result, _ = verify(s, **(inputs | changes))
    assert result.outcome == outcome
    assert code in {f["code"] for f in result.findings}


def test_missing_packaging(factory, registry, inputs):
    with factory() as s:
        result, _ = verify(s, **(inputs | {"packaging": False}))
    assert result.outcome == "Insufficient information"
    assert result.missing == ["packaging"]


def test_expiry_separate_from_inconsistency(factory, registry, inputs):
    with factory() as s:
        result, _ = verify(s, **(inputs | {"today": date(2091, 1, 1)}))
    assert result.outcome == "Expired product"
    assert result.findings[0]["category"] == "expiry"


def test_batch_belongs_to_other_medicine(factory, registry, inputs, service):
    from database.models import Medicine
    service.create(Medicine, dict(manufacturer_id=registry[0]["id"], name="Other"))
    with factory() as s:
        result, _ = verify(s, **(inputs | {"medicine": "Other"}))
    assert "BATCH_MISMATCH" in {f["code"] for f in result.findings}


def test_persistence(factory, registry, inputs, service):
    with transaction(factory) as s:
        result, batch = verify(s, **inputs)
        persist(s, result, batch, inputs["medicine"], inputs["manufacturer"], inputs["batch"])
    row = service.get(Verification, result.verification_id)
    assert json.loads(row["evidence"])["verification_id"] == row["id"]
    with factory() as s:
        assert s.query(Finding).count() == 1
    assert service.dashboard()["outcomes"] == {"Registry match": 1}


def test_dashboard_expiry(service, registry):
    stats = service.dashboard()
    assert (stats["medicines"], stats["manufacturers"], stats["batches"]) == (1, 1, 1)
