from datetime import date
from typing import Annotated
from pydantic import BaseModel, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


class ManufacturerInput(BaseModel):
    code: Code
    name: Name
    address: str = Field(default="", max_length=250)


class MedicineInput(BaseModel):
    manufacturer_id: int = Field(gt=0)
    name: Name
    strength: str = Field(default="", max_length=80)
    form: str = Field(default="", max_length=80)


class MedicinePatch(BaseModel):
    manufacturer_id: int | None = Field(default=None, gt=0)
    name: Name | None = None
    strength: str | None = Field(default=None, max_length=80)
    form: str | None = Field(default=None, max_length=80)


class BatchInput(BaseModel):
    medicine_id: int = Field(gt=0)
    number: str = Field(min_length=1, max_length=80)
    manufactured: date
    expires: date
    quantity: int = Field(ge=0)
    status: str = Field(default="active", min_length=1, max_length=30)


class VerificationInput(BaseModel):
    medicine: str = Field(default="", max_length=160)
    manufacturer: str = Field(default="", max_length=160)
    batch: str = Field(default="", max_length=80)
    manufactured: date | None = None
    expires: date | None = None
