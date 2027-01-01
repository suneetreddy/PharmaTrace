from contextlib import contextmanager
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from .models import Manufacturer, Medicine, Batch, Verification


class Conflict(ValueError):
    pass


@contextmanager
def transaction(factory):
    with factory() as session:
        try:
            yield session
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise Conflict("Record conflicts with an existing or referenced record.") from exc
        except Exception:
            session.rollback()
            raise


def get(session, model, ident):
    obj = session.get(model, ident)
    if obj is None:
        raise LookupError(f"{model.__name__} not found")
    return obj


def create(session, model, values):
    if model is Batch:
        get(session, Medicine, values["medicine_id"])
        if values["expires"] <= values["manufactured"]:
            raise ValueError("Expiry must follow manufacturing date.")
    if model is Medicine:
        get(session, Manufacturer, values["manufacturer_id"])
    obj = model(**values)
    session.add(obj)
    session.flush()
    return obj


def update_medicine(session, ident, values):
    obj = get(session, Medicine, ident)
    if "manufacturer_id" in values:
        get(session, Manufacturer, values["manufacturer_id"])
    for key in ("name", "strength", "form", "manufacturer_id"):
        if key in values:
            setattr(obj, key, values[key])
    session.flush()
    return obj


def delete_medicine(session, ident):
    obj = get(session, Medicine, ident)
    if session.scalar(select(Batch.id).where(Batch.medicine_id == ident).limit(1)):
        raise Conflict("Medicine has registered batches.")
    session.delete(obj)
    session.flush()


def update(session, model, ident, values):
    obj = get(session, model, ident)
    allowed = {Manufacturer: {"code", "name", "address"},
               Batch: {"medicine_id", "number", "manufactured", "expires", "quantity", "status"}}
    if model not in allowed or set(values) - allowed[model]:
        raise ValueError("Unsupported update.")
    if model is Batch:
        if "medicine_id" in values:
            get(session, Medicine, values["medicine_id"])
        if values.get("expires", obj.expires) <= values.get("manufactured", obj.manufactured):
            raise ValueError("Expiry must follow manufacturing date.")
    for key, value in values.items():
        setattr(obj, key, value)
    session.flush()
    return obj


def remove(session, model, ident):
    if model is Medicine:
        return delete_medicine(session, ident)
    if model not in (Manufacturer, Batch):
        raise ValueError("Unsupported deletion.")
    session.delete(get(session, model, ident))
    session.flush()


def search(session, model, query="", **filters):
    stmt = select(model)
    if query:
        column = model.number if model is Batch else model.medicine_name if model is Verification else model.name
        stmt = stmt.where(column.icontains(query, autoescape=True))
    for key, value in filters.items():
        if value is not None:
            stmt = stmt.where(getattr(model, key) == value)
    return list(session.scalars(stmt.order_by(model.id.desc())))


def stats(session, today):
    def count(model, *conditions):
        return session.scalar(select(func.count()).select_from(model).where(*conditions))
    from datetime import timedelta
    return {
        "medicines": count(Medicine), "manufacturers": count(Manufacturer),
        "batches": count(Batch), "attempts": count(Verification),
        "suspicious": count(Verification, Verification.outcome == "Suspicious inconsistencies"),
        "expired_batches": count(Batch, Batch.expires < today),
        "expiring_batches": count(Batch, Batch.expires >= today, Batch.expires <= today + timedelta(days=30)),
        "outcomes": dict(session.execute(select(Verification.outcome, func.count()).group_by(Verification.outcome)).all()),
    }
