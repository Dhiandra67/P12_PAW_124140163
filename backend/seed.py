"""Mengisi basis data dengan data awal dari data/koleksi.json (data UTS).

Jalankan sekali setelah `alembic upgrade head`:
    python seed.py
Aman dijalankan ulang: alat dengan kode yang sudah ada dilewati.
"""
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Alat, Kategori

DATA = Path(__file__).parent / "data" / "koleksi.json"

# Data UTS menulis "Perlu Servis" (S besar) di satu item, sedangkan formulir
# memakai "Perlu servis". Disamakan agar lolos CHECK di basis data.
KONDISI = {"baik": "Baik", "perlu servis": "Perlu servis", "rusak": "Rusak"}


def main() -> None:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    with Session(engine) as db:
        kategori = {k.nama: k for k in db.scalars(select(Kategori))}
        for nama in sorted({d["kategori"] for d in data}):
            if nama not in kategori:
                kategori[nama] = Kategori(nama=nama)
                db.add(kategori[nama])
        db.flush()

        sudah_ada = set(db.scalars(select(Alat.kode_alat)))
        baru = 0
        for d in data:
            if d["kodeAlat"] in sudah_ada:
                continue
            db.add(
                Alat(
                    kode_alat=d["kodeAlat"],
                    judul=d["judul"],
                    kategori_id=kategori[d["kategori"]].id,
                    jumlah=d["jumlah"],
                    kondisi=KONDISI[d["kondisi"].lower()],
                )
            )
            baru += 1
        db.commit()
        print(f"Selesai: {baru} alat ditambahkan, {len(data) - baru} dilewati.")


if __name__ == "__main__":
    main()
