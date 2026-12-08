from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Kategori(Base):
    __tablename__ = "kategori"

    id: Mapped[int] = mapped_column(primary_key=True)
    nama: Mapped[str] = mapped_column(String(50), unique=True)

    alat: Mapped[list["Alat"]] = relationship(back_populates="kategori")


class Alat(Base):
    __tablename__ = "alat"
    __table_args__ = (
        CheckConstraint("jumlah >= 0", name="ck_alat_jumlah"),
        CheckConstraint(
            "kondisi IN ('baik', 'rusak', 'perbaikan')", name="ck_alat_kondisi"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kode: Mapped[str] = mapped_column(String(20), unique=True)
    nama: Mapped[str] = mapped_column(String(100))
    kategori_id: Mapped[int] = mapped_column(
        ForeignKey("kategori.id", ondelete="RESTRICT")
    )
    jumlah: Mapped[int] = mapped_column(default=1, server_default="1")
    kondisi: Mapped[str] = mapped_column(
        String(10), default="baik", server_default="baik"
    )
    catatan: Mapped[str | None] = mapped_column(Text)
    dibuat: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    kategori: Mapped["Kategori"] = relationship(back_populates="alat")

    @property
    def kategori_nama(self) -> str:
        return self.kategori.nama