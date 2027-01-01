from dataclasses import dataclass, asdict
from datetime import date, datetime, timezone
import json
from sqlalchemy import select, func
from database.models import Medicine, Manufacturer, Batch, Verification, Finding


@dataclass
class Result:
    outcome: str
    findings: list
    missing: list
    timestamp: str
    verification_id: int | None = None


def verify(session, medicine="", manufacturer="", batch="", manufactured=None, expires=None, packaging=False, today=None):
    today = today or date.today()
    findings, missing = [], []

    def add(code, category, evidence):
        findings.append({"code": code, "category": category, "evidence": evidence})

    for key, value in (("medicine", medicine), ("manufacturer", manufacturer), ("batch", batch),
                       ("manufactured", manufactured), ("expires", expires), ("packaging", packaging)):
        if not value or isinstance(value, str) and not value.strip():
            missing.append(key)
    medicines = list(session.scalars(select(Medicine).where(func.lower(Medicine.name) == medicine.strip().lower()))) if medicine else []
    if medicine and not medicines:
        add("UNKNOWN_MEDICINE", "inconsistency", "Medicine name is absent from the local registry.")
    matching = [m for m in medicines if m.manufacturer.name.casefold() == manufacturer.strip().casefold()] if manufacturer else medicines
    if medicines and manufacturer and not matching:
        add("MANUFACTURER_MISMATCH", "inconsistency", "Manufacturer does not match the registered medicine.")
    batches = list(session.scalars(select(Batch).where(func.lower(Batch.number) == batch.strip().lower()))) if batch else []
    owned = [b for b in batches if b.medicine_id in {m.id for m in matching}]
    if batch and not batches:
        add("UNKNOWN_BATCH", "inconsistency", "Batch number is absent from the local registry.")
    elif batch and medicines and matching and not owned:
        add("BATCH_MISMATCH", "inconsistency", "Batch belongs to a different registered medicine.")
    selected = owned[0] if owned else None
    if manufactured and manufactured > today:
        add("FUTURE_MANUFACTURE", "date", "Manufacturing date is in the future.")
    if manufactured and expires and expires <= manufactured:
        add("INVALID_EXPIRY", "date", "Expiry must follow manufacturing date.")
    if expires and expires < today:
        add("EXPIRED", "expiry", "Submitted expiry date has passed.")
    if selected:
        if manufactured and selected.manufactured != manufactured:
            add("MANUFACTURE_MISMATCH", "inconsistency", "Manufacturing date differs from registry.")
        if expires and selected.expires != expires:
            add("EXPIRY_MISMATCH", "inconsistency", "Expiry date differs from registry.")
    if any(f["category"] in ("inconsistency", "date") for f in findings):
        outcome = "Suspicious inconsistencies"
    elif any(f["category"] == "expiry" for f in findings):
        outcome = "Expired product"
    elif missing:
        outcome = "Insufficient information"
    else:
        outcome = "Registry match"
    if outcome == "Registry match":
        add("REGISTRY_MATCH", "match", "Submitted fields match the local registry.")
    result = Result(outcome, findings, missing, datetime.now(timezone.utc).isoformat())
    return result, selected


def persist(session, result, selected, medicine, manufacturer, batch, image_id=None):
    row = Verification(medicine_name=medicine, manufacturer_name=manufacturer, batch_number=batch,
                       outcome=result.outcome, evidence=json.dumps(asdict(result)),
                       batch_id=selected.id if selected else None, image_id=image_id,
                       findings=[Finding(**f) for f in result.findings])
    session.add(row)
    session.flush()
    result.verification_id = row.id
    row.evidence = json.dumps(asdict(result))
    return result
