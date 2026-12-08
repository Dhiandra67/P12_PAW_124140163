from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Kategori(Base):
    __tablename__ = "kategori"

    id: Mapped[int] = mapped_column(primary_key=True)
    nama: Mapped[str] = mapped_column(String(30), unique=True)

    alat: Mapped[list["Alat"]] = relationship(back_populates="kategori")


class Alat(Base):
    __tablename__ = "alat"
    __table_args__ = (
        CheckConstraint("jumlah >= 0", name="ck_alat_jumlah"),
        CheckConstraint(
            "kondisi IN ('Baik', 'Perlu servis', 'Rusak')", name="ck_alat_kondisi"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kode_alat: Mapped[str] = mapped_column(String(20), unique=True)
    judul: Mapped[str] = mapped_column(String(100))
    kategori_id: Mapped[int] = mapped_column(
        ForeignKey("kategori.id", ondelete="RESTRICT")
    )
    jumlah: Mapped[int] = mapped_column(default=1, server_default="1")
    kondisi: Mapped[str] = mapped_column(
        String(15), default="Baik", server_default="Baik"
    )

    kategori: Mapped["Kategori"] = relationship(back_populates="alat")
