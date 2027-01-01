from datetime import date, timedelta
from pathlib import Path
import random
from PIL import Image, ImageDraw
from sqlalchemy import select
from .models import Manufacturer, Medicine, Batch
from .repository import create, transaction
from core.verification import verify, persist

DEMO_DIR = Path(__file__).resolve().parents[1] / "datasets" / "synthetic_counterfeit"
NAMES = ["Aster", "Beryl", "Cobalt", "Dahlia", "Ember", "Flint", "Garnet", "Harbor", "Indigo", "Juniper"]


def generate_images(directory=DEMO_DIR):
    directory.mkdir(parents=True, exist_ok=True)
    for i in range(60):
        image = Image.new("RGB", (640, 400), (232, 244, 245))
        draw = ImageDraw.Draw(image)
        draw.rectangle((35, 35, 605, 365), fill="white", outline=(15, 45, 65), width=4)
        draw.rectangle((40, 70, 600, 125), fill=(20, 115, 120))
        draw.text((65, 85), f"FICTIONAL DEMO PACKAGE {i+1:03}", fill="white")
        draw.text((65, 180), "DEMO - NOT FOR MEDICAL USE", fill=(15, 45, 65))
        draw.text((65, 225), f"Sample reference: SIM-{i+1:03}", fill=(15, 45, 65))
        image.save(directory / f"demo-{i+1:03}.png")


def seed(factory, today=None):
    rng = random.Random(42)
    with transaction(factory) as s:
        if s.scalar(select(Manufacturer.id).where(Manufacturer.code == "DEMO-01")):
            return False
        makers = [create(s, Manufacturer, dict(code=f"DEMO-{i+1:02}", name=f"{n} Fictional Labs", address="Demo region")) for i, n in enumerate(NAMES)]
        medicines = [create(s, Medicine, dict(manufacturer_id=m.id, name=f"{NAMES[i]} Sample {j+1}", strength=f"Demo {j+1}", form="Sample")) for i, m in enumerate(makers) for j in range(3)]
        today = today or date.today()
        batches = []
        for i in range(100):
            batches.append(create(s, Batch, dict(medicine_id=medicines[i % 30].id, number=f"SIM-{i+1:03}", manufactured=today-timedelta(days=400), expires=today+timedelta(days=-5 if i % 10 == 0 else 90+i), quantity=rng.randint(10, 500), status="active")))
        for i in range(200):
            b = batches[i % 100]
            m = b.medicine
            args = dict(medicine=m.name, manufacturer=m.manufacturer.name, batch=b.number, manufactured=b.manufactured, expires=b.expires, packaging=True)
            case = i % 8
            if case == 1: args["batch"] = "UNKNOWN"
            if case == 2: args["manufacturer"] = "Unlisted Fictional Labs"
            if case == 3: args["manufactured"] = today + timedelta(days=1)
            if case == 4: args["expires"] = b.manufactured
            if case == 5: args["packaging"] = False
            result, selected = verify(s, **args)
            persist(s, result, selected, args["medicine"], args["manufacturer"], args["batch"])
    return True
