from dataclasses import asdict
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from pharmatrace import __version__
from database.connection import initialize
from database.models import Manufacturer, Medicine, Batch, Verification
from database.repository import Conflict
from app.services import Services
from app.schemas import ManufacturerInput, MedicineInput, MedicinePatch, BatchInput, VerificationInput
from core.images import MAX_BYTES

@asynccontextmanager
async def lifespan(app):
    initialize()
    yield


app = FastAPI(title="PharmaTrace", version=__version__, lifespan=lifespan)
services = Services()


@app.exception_handler(Conflict)
async def conflict_handler(request, exc):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(LookupError)
async def missing_handler(request, exc):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ValueError)
async def value_handler(request, exc):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/system")
def system():
    return {"version": __version__, "phase": 1, "stack": ["FastAPI", "Streamlit", "SQLite", "SQLAlchemy"]}


@app.get("/dashboard")
def dashboard():
    return services.dashboard()


@app.get("/manufacturers")
def manufacturers(q: str = ""):
    return services.list(Manufacturer, q)


@app.post("/manufacturers", status_code=201)
def add_manufacturer(body: ManufacturerInput):
    return services.create(Manufacturer, body.model_dump())


@app.get("/manufacturers/{ident}")
def manufacturer(ident: int):
    return services.get(Manufacturer, ident)


@app.put("/manufacturers/{ident}")
def edit_manufacturer(ident: int, body: ManufacturerInput):
    return services.update(Manufacturer, ident, body.model_dump())


@app.delete("/manufacturers/{ident}", status_code=204)
def remove_manufacturer(ident: int):
    services.remove(Manufacturer, ident)


@app.get("/medicines")
def medicines(q: str = "", manufacturer_id: int | None = None):
    return services.list(Medicine, q, manufacturer_id=manufacturer_id)


@app.get("/medicines/{ident}")
def medicine(ident: int):
    return services.get(Medicine, ident)


@app.post("/medicines", status_code=201)
def add_medicine(body: MedicineInput):
    return services.create(Medicine, body.model_dump())


@app.patch("/medicines/{ident}")
def edit_medicine(ident: int, body: MedicinePatch):
    return services.update_medicine(ident, body.model_dump(exclude_none=True))


@app.delete("/medicines/{ident}", status_code=204)
def remove_medicine(ident: int):
    services.delete_medicine(ident)


@app.get("/batches")
def batches(q: str = "", medicine_id: int | None = None, status: str | None = None):
    return services.list(Batch, q, medicine_id=medicine_id, status=status)


@app.post("/batches", status_code=201)
def add_batch(body: BatchInput):
    return services.create(Batch, body.model_dump())


@app.get("/batches/{ident}")
def batch_detail(ident: int):
    return services.get(Batch, ident)


@app.put("/batches/{ident}")
def edit_batch(ident: int, body: BatchInput):
    return services.update(Batch, ident, body.model_dump())


@app.delete("/batches/{ident}", status_code=204)
def remove_batch(ident: int):
    services.remove(Batch, ident)


@app.post("/verifications", status_code=201)
def submit(body: VerificationInput):
    return asdict(services.verify(body.model_dump()))


@app.post("/verifications/image", status_code=201)
async def submit_image(image: UploadFile = File(...), medicine: str = Form(""),
                       manufacturer: str = Form(""), batch: str = Form(""),
                       manufactured: str = Form(""), expires: str = Form("")):
    body = VerificationInput(medicine=medicine, manufacturer=manufacturer, batch=batch,
                             manufactured=manufactured or None, expires=expires or None)
    data = await image.read(MAX_BYTES + 1)
    return asdict(services.verify(body.model_dump(), data))


@app.get("/verifications")
def history(q: str = "", outcome: str | None = None):
    return services.list(Verification, q, outcome=outcome)


@app.get("/verifications/{ident}")
def verification(ident: int):
    return services.get(Verification, ident)
