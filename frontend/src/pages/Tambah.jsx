import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import useKoleksi from '../hooks/useKoleksi.js'
import { saranKategori } from '../api.js'
import './Tambah.css'

const KATEGORI = ['Komputer', 'Jaringan', 'Elektronika', 'Alat Ukur']
const KONDISI = ['Baik', 'Perlu servis', 'Rusak']
const AMBANG = 0.6 // di bawah ini saran AI tidak dipakai otomatis

const AWAL = {
  judul: '',
  kategori: KATEGORI[0],
  kodeAlat: '',
  jumlah: 1,
  kondisi: KONDISI[0],
}

export default function Tambah() {
  const navigate = useNavigate()
  const { tambah, loading } = useKoleksi()
  const [form, setForm] = useState(AWAL)
  const [errorJudul, setErrorJudul] = useState('')
  const [errorKode, setErrorKode] = useState('')
  const [errorServer, setErrorServer] = useState('')
  const [menyimpan, setMenyimpan] = useState(false)
  const [memuatSaran, setMemuatSaran] = useState(false)
  const [saran, setSaran] = useState(null) // { kategori, keyakinan } dari AI
  const [galatSaran, setGalatSaran] = useState('')
  const kendali = useRef(null)

  // Hentikan permintaan AI yang masih jalan bila halaman ditinggalkan.
  useEffect(() => () => kendali.current?.abort(), [])

  function handleUbah(e) {
    const { name, value } = e.target
    setForm({ ...form, [name]: value })
    if (name === 'judul') setSaran(null)
    if (name === 'judul') setErrorJudul('')
    if (name === 'kodeAlat') setErrorKode('')
    setErrorServer('')
  }

  async function mintaSaran() {
    if (!form.judul.trim()) {
      setErrorJudul('Isi judul dulu untuk meminta saran kategori')
      return
    }
    const k = new AbortController()
    kendali.current = k
    setMemuatSaran(true)
    setGalatSaran('')
    setSaran(null)
    try {
      const hasil = await saranKategori(form.judul.trim(), k.signal)
      setSaran(hasil)
      // Keyakinan tinggi: isi dropdown, tetap bisa diganti pengguna.
      if (hasil.keyakinan >= AMBANG) {
        setForm((lama) => ({ ...lama, kategori: hasil.kategori }))
      }
    } catch (err) {
      if (err.name === 'AbortError') return // dibatalkan pengguna, bukan galat
      setGalatSaran(`Saran AI gagal didapat (${err.message}). Silakan pilih kategori sendiri.`)
    } finally {
      if (kendali.current === k) setMemuatSaran(false)
    }
  }

  async function handleSimpan(e) {
    e.preventDefault()

    let valid = true
    if (!form.judul.trim()) {
      setErrorJudul('Judul wajib diisi')
      valid = false
    }
    if (!form.kodeAlat.trim()) {
      setErrorKode('Kode alat wajib diisi')
      valid = false
    }
    if (!valid) return

    setMenyimpan(true)
    try {
      await tambah({
        ...form,
        judul: form.judul.trim(),
        kodeAlat: form.kodeAlat.trim(),
        jumlah: Number(form.jumlah),
      })
      navigate('/koleksi')
    } catch (err) {
      setErrorServer(err.message)
    } finally {
      setMenyimpan(false)
    }
  }

  return (
    <section>
      <h1>Tambah Alat</h1>
      <form className="formulir" onSubmit={handleSimpan} noValidate>
        <label htmlFor="judul">Judul</label>
        <input id="judul" name="judul" type="text" value={form.judul} onChange={handleUbah} />
        {errorJudul && <p role="alert">{errorJudul}</p>}

        <label htmlFor="kategori">Kategori</label>
        <select id="kategori" name="kategori" value={form.kategori} onChange={handleUbah}>
          {KATEGORI.map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>

        <div className="saran-ai">
          <div>
            <button type="button" onClick={mintaSaran} disabled={memuatSaran}>
              Sarankan kategori (AI)
            </button>
            {memuatSaran && (
              <button type="button" onClick={() => kendali.current?.abort()}>
                Batal
              </button>
            )}
          </div>
          {memuatSaran && <p role="status">Meminta saran, biasanya 5 sampai 15 detik...</p>}
          {galatSaran && <p role="alert">{galatSaran}</p>}
          {saran && saran.keyakinan >= AMBANG && (
            <p role="status">
              <span className="label-ai">Dibuat AI</span> Saran: {saran.kategori} (
              {Math.round(saran.keyakinan * 100)}%). Periksa sebelum disimpan; kategori bisa diganti di atas.
            </p>
          )}
          {saran && saran.keyakinan < AMBANG && (
            <p role="status">
              <span className="label-ai">Dibuat AI</span> Belum yakin (keyakinan{' '}
              {Math.round(saran.keyakinan * 100)}%). Silakan pilih kategori sendiri.
            </p>
          )}
        </div>

        <label htmlFor="kodeAlat">Kode Alat</label>
        <input id="kodeAlat" name="kodeAlat" type="text" value={form.kodeAlat} onChange={handleUbah} />
        {errorKode && <p role="alert">{errorKode}</p>}

        <label htmlFor="jumlah">Jumlah</label>
        <input id="jumlah" name="jumlah" type="number" min="0" value={form.jumlah} onChange={handleUbah} />

        <label htmlFor="kondisi">Kondisi</label>
        <select id="kondisi" name="kondisi" value={form.kondisi} onChange={handleUbah}>
          {KONDISI.map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>

        {errorServer && <p role="alert">{errorServer}</p>}

        <button type="submit" disabled={loading || menyimpan}>
          {menyimpan ? 'Menyimpan...' : 'Simpan'}
        </button>
      </form>
    </section>
  )
}