from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import SaranIn, SaranOut, batasi, sistem_kategori, tanya_llm
from app.database import get_db
from app.models import Alat, Kategori

app = FastAPI(title="API Inventaris Laboratorium")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vite dev server
        "http://127.0.0.1:5173",
        "https://dhiandra67.github.io",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

Kondisi = Literal["Baik", "Perlu servis", "Rusak"]


# Bentuk JSON sengaja sama dengan data di website UTS
# (id, judul, kategori, kodeAlat, jumlah, kondisi).
class AlatIn(BaseModel):
    judul: str = Field(..., min_length=1, max_length=100)
    kategori: str = Field(..., min_length=1)
    kodeAlat: str = Field(..., min_length=1, max_length=20)
    jumlah: int = Field(default=1, ge=0)
    kondisi: Kondisi = "Baik"


class AlatOut(BaseModel):
    id: int
    judul: str
    kategori: str
    kodeAlat: str
    jumlah: int
    kondisi: str


class KategoriIn(BaseModel):
    nama: str = Field(..., min_length=1, max_length=30)


class KategoriOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nama: str


def ke_out(alat: Alat) -> AlatOut:
    return AlatOut(
        id=alat.id,
        judul=alat.judul,
        kategori=alat.kategori.nama,
        kodeAlat=alat.kode_alat,
        jumlah=alat.jumlah,
        kondisi=alat.kondisi,
    )


def ambil_alat(db: Session, id: int) -> Alat:
    alat = db.get(Alat, id)
    if alat is None:
        raise HTTPException(status_code=404, detail="Alat tidak ditemukan")
    return alat


def cari_kategori(db: Session, nama: str) -> Kategori:
    kategori = db.scalar(select(Kategori).where(Kategori.nama == nama))
    if kategori is None:
        raise HTTPException(status_code=422, detail=f"Kategori '{nama}' tidak ditemukan")
    return kategori


def kode_dipakai(db: Session, kode: str, kecuali_id: int | None = None) -> bool:
    stmt = select(Alat.id).where(Alat.kode_alat == kode)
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


# ---------- AI: saran kategori ----------
@app.post(
    "/ai/saran-kategori",
    response_model=SaranOut,
    dependencies=[Depends(batasi)],
)
async def saran_kategori(data: SaranIn, db: Session = Depends(get_db)):
    daftar = list(db.scalars(select(Kategori.nama).order_by(Kategori.id)))
    jawaban = await tanya_llm(sistem_kategori(daftar), f"<judul>{data.judul}</judul>")
    try:
        hasil = SaranOut.model_validate_json(jawaban)
    except ValidationError:
        raise HTTPException(status_code=502, detail="Jawaban AI tidak sesuai format")
    if hasil.kategori not in daftar:
        raise HTTPException(status_code=502, detail="Kategori dari AI tidak dikenal")
    return hasil


# ---------- Alat ----------
@app.get("/alat", response_model=list[AlatOut])
def daftar_alat(
    kondisi: Kondisi | None = None,
    kategori: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = select(Alat).join(Kategori).order_by(Alat.id)
    if kondisi is not None:
        stmt = stmt.where(Alat.kondisi == kondisi)
    if kategori is not None:
        stmt = stmt.where(Kategori.nama == kategori)
    return [ke_out(a) for a in db.scalars(stmt).all()]


# Harus di atas /alat/{id} agar kata "ringkasan" tidak dibaca sebagai id.
@app.get("/alat/ringkasan")
def ringkasan_alat(db: Session = Depends(get_db)):
    total_jenis = db.scalar(select(func.count(Alat.id)))
    total_unit = db.scalar(select(func.coalesce(func.sum(Alat.jumlah), 0)))
    per_kondisi = db.execute(
        select(Alat.kondisi, func.sum(Alat.jumlah)).group_by(Alat.kondisi)
    ).all()
    per_kategori = db.execute(
        select(Kategori.nama, func.count(Alat.id))
        .outerjoin(Alat, Alat.kategori_id == Kategori.id)
        .group_by(Kategori.nama)
        .order_by(Kategori.nama)
    ).all()
    return {
        "total_jenis": int(total_jenis),
        "total_unit": int(total_unit),
        "per_kondisi": {k: int(n) for k, n in per_kondisi},
        "per_kategori": {k: int(n) for k, n in per_kategori},
    }


@app.get("/alat/{id}", response_model=AlatOut)
def detail_alat(id: int, db: Session = Depends(get_db)):
    return ke_out(ambil_alat(db, id))


@app.post("/alat", response_model=AlatOut, status_code=201)
def tambah_alat(data: AlatIn, db: Session = Depends(get_db)):
    kategori = cari_kategori(db, data.kategori)
    if kode_dipakai(db, data.kodeAlat):
        raise HTTPException(status_code=409, detail="Kode alat sudah dipakai")
    baru = Alat(
        kode_alat=data.kodeAlat,
        judul=data.judul,
        kategori_id=kategori.id,
        jumlah=data.jumlah,
        kondisi=data.kondisi,
    )
    db.add(baru)
    db.commit()
    db.refresh(baru)
    return ke_out(baru)


@app.put("/alat/{id}", response_model=AlatOut)
def ubah_alat(id: int, data: AlatIn, db: Session = Depends(get_db)):
    alat = ambil_alat(db, id)
    kategori = cari_kategori(db, data.kategori)
    if kode_dipakai(db, data.kodeAlat, kecuali_id=id):
        raise HTTPException(status_code=409, detail="Kode alat sudah dipakai")
    alat.kode_alat = data.kodeAlat
    alat.judul = data.judul
    alat.kategori_id = kategori.id
    alat.jumlah = data.jumlah
    alat.kondisi = data.kondisi
    db.commit()
    db.refresh(alat)
    return ke_out(alat)


@app.delete("/alat/{id}", status_code=204)
def hapus_alat(id: int, db: Session = Depends(get_db)):
    alat = ambil_alat(db, id)
    db.delete(alat)
    db.commit()
    return Response(status_code=204)
