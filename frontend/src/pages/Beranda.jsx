import { Link } from 'react-router-dom'
import useKoleksi from '../hooks/useKoleksi.js'
import mahasiswa from '../../mahasiswa.json'
import './Beranda.css'

export default function Beranda() {
  const { items, loading } = useKoleksi()
  const jumlahKategori = new Set(items.map((item) => item.kategori)).size

  return (
    <section className="beranda" id="beranda-utama">
      <h1 id="beranda-judul">Inventaris Laboratorium</h1>
      <p className="beranda-tema">Tema: {mahasiswa.tema}</p>

      <div id="beranda-statistik">
        {loading ? (
          <p className="beranda-memuat">Memuat ringkasan...</p>
        ) : (
          <>
            <p className="beranda-ringkasan">
              Ada {items.length} item dalam {jumlahKategori} kategori.
            </p>
            <div className="beranda-kartu-wadah">
              <div className="beranda-kartu">
                <span className="beranda-angka">{items.length}</span>
                <span className="beranda-label">Item</span>
              </div>
              <div className="beranda-kartu">
                <span className="beranda-angka">{jumlahKategori}</span>
                <span className="beranda-label">Kategori</span>
              </div>
            </div>
          </>
        )}
      </div>

      <Link className="beranda-tombol" to="/koleksi">
        Lihat semua item
      </Link>
    </section>
  )
}