from collections import Counter  # Counter: menghitung kemunculan tiap nilai

from .models import (AKTIF, COCOK, SELESAI, DITUTUP, Barang, BarangHilang,
                     BarangTemuan, dari_dict)
from .storage import muat, simpan
from .validasi import wajib_isi


def urutkan(data, kunci=lambda b: b.id, terbalik=False):
    hasil = list(data)  # salinan: data asli tidak berubah
    for i in range(1, len(hasil)):
        x, j = hasil[i], i - 1
        while j >= 0 and kunci(hasil[j]) > kunci(x):
            hasil[j + 1] = hasil[j]
            j -= 1
        hasil[j + 1] = x
    return hasil[::-1] if terbalik else hasil


def cari_biner(data, id):
    kiri, kanan = 0, len(data) - 1
    while kiri <= kanan:
        tengah = (kiri + kanan) // 2
        if data[tengah].id == id:
            return data[tengah]
        if data[tengah].id < id:
            kiri = tengah + 1
        else:
            kanan = tengah - 1
    return None


def hitung_status(*barang):
    return dict(Counter(b.status for b in barang))


class DaftarBarang:
    def __init__(self, path=None):
        self.path = path
        self.peringatan = None  # pesan untuk UI jika file bermasalah
        self.data = []
        if path:
            mentah, self.peringatan = muat(path)
            try:
                # urut by id: syarat binary search di cari_by_id
                self.data = urutkan([dari_dict(d) for d in mentah])
            except (KeyError, TypeError, ValueError) as e:
                self.peringatan = f"Isi file data tidak valid ({e}). Dimulai dengan data kosong."

    def simpan(self):
        if self.path:
            simpan(self.path, [b.to_dict() for b in self.data])

    def laporkan(self, kelas, *nilai):
        if len(nilai) != len(kelas.form):
            raise ValueError("Jumlah isian tidak sesuai.")
        wajib_isi(**dict(zip(kelas.form, nilai)))
        barang = kelas(max((b.id for b in self.data), default=0) + 1, *nilai)
        assert isinstance(barang, Barang)
        self.data.append(barang)  # id terbesar baru => urutan id tetap menaik
        self.simpan()
        return barang

    def cari(self, kunci="", **filter):
        kunci = kunci.lower()
        hasil = [b for b in self.data
                 if any(kunci in t.lower() for t in (b.nama, b.deskripsi, b.lokasi))]
        for atribut, nilai in filter.items():
            hasil = [b for b in hasil if getattr(b, atribut) == nilai]
        return hasil

    def cari_by_id(self, id):
        return cari_biner(self.data, id)

    def _ambil(self, id, kelas=Barang):
        b = self.cari_by_id(id)
        if b is None:
            raise ValueError("ID tidak ditemukan.")
        if not isinstance(b, kelas):
            raise ValueError(f"ID {id} bukan laporan {kelas.jenis.lower()}.")
        return b

    def cocokkan(self, id_temuan, id_hilang):
        t = self._ambil(id_temuan, BarangTemuan)
        h = self._ambil(id_hilang, BarangHilang)
        if t.tahap != AKTIF or h.tahap != AKTIF:
            raise ValueError("Kedua laporan harus berstatus aktif.")
        t.tahap = h.tahap = COCOK
        t.id_terkait, h.id_terkait = h.id, t.id
        self.simpan()
        return f"Laporan temuan ID {t.id} dicocokkan dengan laporan hilang ID {h.id}."

    def serah_terima(self, id):
        b = self._ambil(id)
        if b.tahap != COCOK:
            raise ValueError("Laporan ini belum dicocokkan. Lakukan pencocokan dulu.")
        p = self.cari_by_id(b.id_terkait)
        if p is None or p.tahap != COCOK:
            raise ValueError("Data pasangan tidak valid, serah terima dibatalkan.")
        b.tahap = p.tahap = SELESAI
        self.simpan()
        return (f"Serah terima berhasil.\nLaporan ID {b.id}: {b.status}\n"
                f"Laporan ID {p.id}: {p.status}")

    def batalkan(self, id):
        b = self._ambil(id)
        if b.tahap != COCOK:
            raise ValueError("Laporan ini tidak sedang dalam status cocok.")
        for x in (b, self.cari_by_id(b.id_terkait)):
            if x:
                x.tahap, x.id_terkait = AKTIF, 0
        self.simpan()
        return "Kecocokan dibatalkan, kedua laporan kembali aktif."

    def tutup(self, id):
        b = self._ambil(id, BarangHilang)
        if b.tahap != AKTIF:
            raise ValueError("Laporan ini sudah dicocokkan, selesai, atau sudah ditutup.")
        b.tahap = DITUTUP
        self.simpan()
        return f"Laporan hilang ID {b.id} ditutup: {b.status}"
