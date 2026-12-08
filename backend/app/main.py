from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Alat, Kategori

app = FastAPI(title="API Inventaris Laboratorium")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://dhiandra67.github.io",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:3000",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

Kondisi = Literal["baik", "rusak", "perbaikan"]


class KategoriIn(BaseModel):
    nama: str = Field(..., min_length=1, max_length=50)


class KategoriOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nama: str


class AlatIn(BaseModel):
    kode: str = Field(..., min_length=1, max_length=20)
    nama: str = Field(..., min_length=1, max_length=100)
    kategori_id: int
    jumlah: int = Field(default=1, ge=0)
    kondisi: Kondisi = "baik"
    catatan: str | None = None


class AlatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    kode: str
    nama: str
    kategori_id: int
    kategori_nama: str
    jumlah: int
    kondisi: str
    catatan: str | None


def ambil_alat(db: Session, id: int) -> Alat:
    alat = db.get(Alat, id)
    if alat is None:
        raise HTTPException(status_code=404, detail="Alat tidak ditemukan")
    return alat


def cek_kategori(db: Session, kategori_id: int) -> None:
    if db.get(Kategori, kategori_id) is None:
        raise HTTPException(status_code=422, detail="Kategori tidak ditemukan")


def kode_dipakai(db: Session, kode: str, kecuali_id: int | None = None) -> bool:
    stmt = select(Alat.id).where(Alat.kode == kode)
    if kecuali_id is not None:
        stmt = stmt.where(Alat.id != kecuali_id)
    return db.scalar(stmt) is not None


@app.get("/")
def beranda():
    return {"pesan": "API Inventaris Laboratorium berjalan"}


# ---------- Kategori ----------
@app.get("/kategori", response_model=list[KategoriOut])
def daftar_kategori(db: Session = Depends(get_db)):
    return db.scalars(select(Kategori).order_by(Kategori.id)).all()


@app.post("/kategori", response_model=KategoriOut, status_code=201)
def tambah_kategori(data: KategoriIn, db: Session = Depends(get_db)):
    if db.scalar(select(Kategori).where(Kategori.nama == data.nama)):
        raise HTTPException(status_code=409, detail="Kategori sudah ada")
    baru = Kategori(nama=data.nama)
    db.add(baru)
    db.commit()
    db.refresh(baru)
    return baru


# ---------- Alat ----------
@app.get("/alat", response_model=list[AlatOut])
def daftar_alat(
    kondisi: Kondisi | None = None,
    kategori_id: int | None = None,
    db: Session = Depends(get_db),
):
    stmt = select(Alat).order_by(Alat.nama)
    if kondisi is not None:
        stmt = stmt.where(Alat.kondisi == kondisi)
    if kategori_id is not None:
        stmt = stmt.where(Alat.kategori_id == kategori_id)
    return [AlatOut.model_validate(a) for a in db.scalars(stmt).all()]


# Harus di atas /alat/{id} agar "ringkasan" tidak dibaca sebagai id.
@app.get("/alat/ringkasan")
def ringkasan_alat(db: Session = Depends(get_db)):
    total_jenis = db.scalar(select(func.count(Alat.id)))
    total_unit = db.scalar(select(func.coalesce(func.sum(Alat.jumlah), 0)))
    baris = db.execute(
        select(Alat.kondisi, func.sum(Alat.jumlah)).group_by(Alat.kondisi)
    ).all()
    return {
        "total_jenis": int(total_jenis),
        "total_unit": int(total_unit),
        "per_kondisi": {kondisi: int(jumlah) for kondisi, jumlah in baris},
    }


@app.get("/alat/{id}", response_model=AlatOut)
def detail_alat(id: int, db: Session = Depends(get_db)):
    return AlatOut.model_validate(ambil_alat(db, id))


@app.post("/alat", response_model=AlatOut, status_code=201)
def tambah_alat(data: AlatIn, db: Session = Depends(get_db)):
    cek_kategori(db, data.kategori_id)
    if kode_dipakai(db, data.kode):
        raise HTTPException(status_code=409, detail="Kode alat sudah ada")
    baru = Alat(**data.model_dump())
    db.add(baru)
    db.commit()
    db.refresh(baru)
    return AlatOut.model_validate(baru)


@app.put("/alat/{id}", response_model=AlatOut)
def ubah_alat(id: int, data: AlatIn, db: Session = Depends(get_db)):
    alat = ambil_alat(db, id)
    cek_kategori(db, data.kategori_id)
    if kode_dipakai(db, data.kode, kecuali_id=id):
        raise HTTPException(status_code=409, detail="Kode alat sudah ada")
    for kolom, nilai in data.model_dump().items():
        setattr(alat, kolom, nilai)
    db.commit()
    db.refresh(alat)
    return AlatOut.model_validate(alat)


@app.delete("/alat/{id}", status_code=204)
def hapus_alat(id: int, db: Session = Depends(get_db)):
    alat = ambil_alat(db, id)
    db.delete(alat)
    db.commit()
    return Response(status_code=204)