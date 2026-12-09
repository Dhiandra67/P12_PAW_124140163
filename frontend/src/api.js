// Lapisan akses ke API FastAPI. Semua pemanggilan fetch ada di sini.
const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

async function request(path, options = {}) {
  let res
  try {
    res = await fetch(`${API_URL}${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    })
  } catch (err) {
    if (err.name === 'AbortError') throw err // dibatalkan pengguna, bukan galat jaringan
    throw new Error('Tidak dapat terhubung ke server API. Pastikan server FastAPI sudah berjalan.')
  }

  if (res.status === 204) return null

  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const detail = data?.detail
    const pesan = Array.isArray(detail)
      ? detail.map((d) => `${d.loc.at(-1)}: ${d.msg}`).join(', ')
      : detail
    throw new Error(pesan || `Permintaan gagal (status ${res.status})`)
  }
  return data
}

export const ambilAlat = (kondisi) =>
  request(kondisi ? `/alat?kondisi=${encodeURIComponent(kondisi)}` : '/alat')
export const ambilRingkasan = () => request('/alat/ringkasan')
export const tambahAlat = (alat) =>
  request('/alat', { method: 'POST', body: JSON.stringify(alat) })
export const ubahAlat = (id, alat) =>
  request(`/alat/${id}`, { method: 'PUT', body: JSON.stringify(alat) })
export const hapusAlat = (id) => request(`/alat/${id}`, { method: 'DELETE' })
export const saranKategori = (judul, signal) =>
  request('/ai/saran-kategori', { method: 'POST', body: JSON.stringify({ judul }), signal })
