const API_URL = "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (res.status === 204) return null;
  const data = await res.json();
  if (!res.ok) {
    const pesan = Array.isArray(data.detail)
      ? data.detail.map((d) => d.msg).join(", ")
      : data.detail;
    throw new Error(pesan || "Terjadi kesalahan");
  }
  return data;
}

const ambilAlat = (kondisi) =>
  request(kondisi ? `/alat?kondisi=${kondisi}` : "/alat");
const ambilRingkasan = () => request("/alat/ringkasan");
const ambilKategori = () => request("/kategori");
const tambahAlat = (alat) =>
  request("/alat", { method: "POST", body: JSON.stringify(alat) });
const ubahAlat = (id, alat) =>
  request(`/alat/${id}`, { method: "PUT", body: JSON.stringify(alat) });
const hapusAlat = (id) => request(`/alat/${id}`, { method: "DELETE" });