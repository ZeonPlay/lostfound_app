import os
import tempfile
import unittest

from lostfoundkampus.models import COCOK, SELESAI, BarangHilang, BarangTemuan
from lostfoundkampus.services import DaftarBarang, cari_biner, hitung_status, urutkan


def contoh():
    d = DaftarBarang()
    d.laporkan(BarangHilang, "Dompet", "Hitam", "Kantin", "Andi", "0812")
    d.laporkan(BarangHilang, "Kunci", "Gantungan biru", "Perpustakaan", "Sari", "0813")
    d.laporkan(BarangTemuan, "Dompet kulit", "Hitam", "Kantin", "Budi", "Satpam")
    return d


class TestDaftarBarang(unittest.TestCase):
    def test_urutkan_naik_dan_turun(self):
        d = contoh()
        nama = lambda hasil: [b.nama for b in hasil]
        self.assertEqual(nama(urutkan(d.data, kunci=lambda b: b.nama)), ["Dompet", "Dompet kulit", "Kunci"])
        self.assertEqual(urutkan(d.data, terbalik=True)[0].id, 3)

    def test_cari_kata_kunci_dan_filter(self):
        d = contoh()
        self.assertEqual(len(d.cari("DOMPET")), 2)  # tidak peka huruf besar/kecil
        self.assertEqual([b.id for b in d.cari("dompet", jenis="TEMUAN")], [3])
        self.assertEqual(d.cari("tidak ada"), [])

    def test_cari_biner(self):
        d = contoh()
        self.assertEqual(cari_biner(d.data, 2).nama, "Kunci")
        self.assertIsNone(cari_biner(d.data, 99))

    def test_cocokkan_lalu_serah_terima(self):
        d = contoh()
        d.cocokkan(3, 1)
        self.assertEqual(d.cari_by_id(1).tahap, COCOK)
        d.serah_terima(1)
        self.assertEqual(d.cari_by_id(3).tahap, SELESAI)
        self.assertEqual(hitung_status(*d.data), {"Sudah Diterima": 1, "Belum Ditemukan": 1, "Sudah Diserahkan": 1})

    def test_input_tidak_valid_raise_valueerror(self):
        d = contoh()
        with self.assertRaises(ValueError):
            d.laporkan(BarangHilang, "", "x", "y", "z", "w")  # kolom wajib kosong
        with self.assertRaises(ValueError):
            d.cocokkan(1, 3)  # urutan salah: 1 bukan temuan

    def test_simpan_dan_muat_ulang(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data.json")
            d = DaftarBarang(path)
            d.laporkan(BarangTemuan, "Payung", "Merah", "Aula", "Budi", "Satpam")
            ulang = DaftarBarang(path)
            self.assertEqual(ulang.cari_by_id(1).detail["Nama penemu"], "Budi")
            self.assertIsNone(ulang.peringatan)

    def test_file_rusak_tidak_crash(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write("{bukan json")
            d = DaftarBarang(path)
            self.assertEqual(d.data, [])
            self.assertIsNotNone(d.peringatan)


if __name__ == "__main__":
    unittest.main()
