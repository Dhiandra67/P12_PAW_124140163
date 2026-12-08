import { useEffect, useState } from 'react'
import { KoleksiContext } from './koleksiContext.js'
import { ambilAlat, hapusAlat, tambahAlat } from '../api.js'

export function KoleksiProvider({ children }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    let dibatalkan = false
    async function muat() {
      try {
        const data = await ambilAlat()
        if (!dibatalkan) setItems(data)
      } catch (err) {
        if (!dibatalkan) setError(err.message)
      } finally {
        if (!dibatalkan) setLoading(false)
      }
    }
    muat()
    return () => {
      dibatalkan = true
    }
  }, [])

  // Kedua fungsi mengembalikan Promise. Kalau API menolak, error dilempar
  // supaya halaman pemanggil bisa menampilkan pesannya.
  const tambah = async (item) => {
    const baru = await tambahAlat(item)
    setItems((lama) => [...lama, baru])
    return baru
  }

  const hapus = async (id) => {
    await hapusAlat(id)
    setItems((lama) => lama.filter((item) => item.id !== id))
  }

  return (
    <KoleksiContext.Provider value={{ items, loading, error, tambah, hapus }}>
      {children}
    </KoleksiContext.Provider>
  )
}
