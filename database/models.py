from datetime import date, datetime, timezone
from sqlalchemy import String, Text, Date, DateTime, ForeignKey, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Manufacturer(Base):
    __tablename__ = "manufacturers"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    address: Mapped[str] = mapped_column(String(250), default="")


class Medicine(Base):
    __tablename__ = "medicines"
    __table_args__ = (UniqueConstraint("manufacturer_id", "name", "strength"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    manufacturer_id: Mapped[int] = mapped_column(ForeignKey("manufacturers.id"), index=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    strength: Mapped[str] = mapped_column(String(80), default="")
    form: Mapped[str] = mapped_column(String(80), default="")
    manufacturer: Mapped[Manufacturer] = relationship()


class Batch(Base):
    __tablename__ = "batches"
    __table_args__ = (UniqueConstraint("medicine_id", "number"), CheckConstraint("quantity >= 0"))
    id: Mapped[int] = mapped_column(primary_key=True)
    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id"), index=True)
    number: Mapped[str] = mapped_column(String(80), index=True)
    manufactured: Mapped[date] = mapped_column(Date)
    expires: Mapped[date] = mapped_column(Date, index=True)
    quantity: Mapped[int] = mapped_column(default=0)
    status: Mapped[str] = mapped_column(String(30), default="active")
    medicine: Mapped[Medicine] = relationship()


class ImageMetadata(Base):
    __tablename__ = "images"
    id: Mapped[int] = mapped_column(primary_key=True)
    path: Mapped[str] = mapped_column(String(250))
    width: Mapped[int]
    height: Mapped[int]
    format: Mapped[str] = mapped_column(String(12))
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Verification(Base):
    __tablename__ = "verifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    medicine_name: Mapped[str] = mapped_column(String(160), default="")
    manufacturer_name: Mapped[str] = mapped_column(String(160), default="")
    batch_number: Mapped[str] = mapped_column(String(80), default="")
    outcome: Mapped[str] = mapped_column(String(60), index=True)
    evidence: Mapped[str] = mapped_column(Text)
    image_id: Mapped[int | None] = mapped_column(ForeignKey("images.id"))
    batch_id: Mapped[int | None] = mapped_column(ForeignKey("batches.id"))
    findings: Mapped[list["Finding"]] = relationship(cascade="all, delete-orphan")


class Finding(Base):
    __tablename__ = "findings"
    id: Mapped[int] = mapped_column(primary_key=True)
    verification_id: Mapped[int] = mapped_column(ForeignKey("verifications.id"), index=True)
    code: Mapped[str] = mapped_column(String(60))
    category: Mapped[str] = mapped_column(String(30))
    evidence: Mapped[str] = mapped_column(Text)
