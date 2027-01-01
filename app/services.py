from datetime import date
from sqlalchemy import inspect
from database.connection import Session
from database.models import Manufacturer, Medicine, Batch, Verification, ImageMetadata
from database import repository as repo
from core.verification import verify, persist
from core.images import preprocess, store_image


def serialize(row):
    return {col.key: getattr(row, col.key) for col in inspect(row).mapper.column_attrs}


class Services:
    def __init__(self, factory=Session):
        self.factory = factory

    def list(self, model, query="", **filters):
        with self.factory() as s:
            return [serialize(r) for r in repo.search(s, model, query, **filters)]

    def create(self, model, values):
        with repo.transaction(self.factory) as s:
            return serialize(repo.create(s, model, values))

    def get(self, model, ident):
        with self.factory() as s:
            return serialize(repo.get(s, model, ident))

    def update_medicine(self, ident, values):
        with repo.transaction(self.factory) as s:
            return serialize(repo.update_medicine(s, ident, values))

    def delete_medicine(self, ident):
        with repo.transaction(self.factory) as s:
            repo.delete_medicine(s, ident)

    def update(self, model, ident, values):
        with repo.transaction(self.factory) as s:
            return serialize(repo.update(s, model, ident, values))

    def remove(self, model, ident):
        with repo.transaction(self.factory) as s:
            repo.remove(s, model, ident)

    def dashboard(self):
        with self.factory() as s:
            return repo.stats(s, date.today())

    def verify(self, values, image=None):
        image_info = preprocess(image) if image else None
        with repo.transaction(self.factory) as s:
            image_id = None
            if image_info:
                original, _, _, fmt = image_info
                name = store_image(original, fmt)
                meta = ImageMetadata(path=name, width=original.width, height=original.height, format=fmt)
                s.add(meta)
                s.flush()
                image_id = meta.id
            args = dict(values, packaging=bool(image))
            result, selected = verify(s, **args)
            return persist(s, result, selected, args.get("medicine", ""), args.get("manufacturer", ""), args.get("batch", ""), image_id)
