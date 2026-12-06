"""Unit test untuk logika data di lostfoundkampus.services (tanpa UI).

Jalankan dari folder project dengan: python -m unittest -v
"""

import json
import os
import tempfile
import unittest

from lostfoundkampus.models import (
    AKTIF,
    COCOK,
    DITUTUP,
    SELESAI,
    BarangHilang,
    BarangTemuan,
)
from lostfoundkampus.services import (
    DaftarBarang,
    cari_biner,
    hitung_status,
    urutkan,
)


def buat_contoh():
    """Membuat DaftarBarang tanpa file berisi 3 laporan contoh:
    ID 1 dompet hilang, ID 2 kunci hilang, ID 3 dompet temuan.
    """
    daftar = DaftarBarang()
    daftar.laporkan(
        BarangHilang,
        "Dompet",
        "Hitam",
        "Kantin",
        "Andi",
        "0812",
    )
    daftar.laporkan(
        BarangHilang,
        "Kunci",
        "Gantungan biru",
        "Perpustakaan",
        "Sari",
        "0813",
    )
    daftar.laporkan(
        BarangTemuan,
        "Dompet kulit",
        "Hitam",
        "Kantin",
        "Budi",
        "Satpam",
    )
    return daftar


class TestDaftarBarang(unittest.TestCase):
    """Kumpulan pengujian untuk sorting, searching, proses laporan, dan file."""
    def test_urutkan_naik_dan_turun(self):
        """Merge Sort mengurutkan naik dan turun tanpa mengubah data asli."""
        daftar = buat_contoh()
        nama = lambda hasil: [barang.nama for barang in hasil]

        hasil_naik = urutkan(daftar.data, kunci=lambda barang: barang.nama)
        self.assertEqual(
            nama(hasil_naik),
            ["Dompet", "Dompet kulit", "Kunci"],
        )

        hasil_turun = urutkan(daftar.data, terbalik=True)
        self.assertEqual(hasil_turun[0].id, 3)

        # Sorting mengembalikan daftar baru dan tidak mengubah daftar asli.
        self.assertEqual([barang.id for barang in daftar.data], [1, 2, 3])

    def test_cari_kata_kunci_dan_filter(self):
        """Pencarian kata kunci, ID, dan filter jenis memberi hasil yang benar."""
        daftar = buat_contoh()

        self.assertEqual(len(daftar.cari("DOMPET")), 2)
        self.assertEqual([b.id for b in daftar.cari("dompet", jenis="TEMUAN")], [3])
        self.assertEqual([b.id for b in daftar.cari("2")], [2])
        self.assertEqual([b.id for b in daftar.cari("TEMUAN")], [3])
        self.assertEqual(daftar.cari("tidak ada"), [])

    def test_cari_biner(self):
        """Binary Search menemukan ID yang ada dan mengembalikan None jika tidak ada."""
        daftar = buat_contoh()

        self.assertEqual(cari_biner(daftar.data, 2).nama, "Kunci")
        self.assertIsNone(cari_biner(daftar.data, 99))

    def test_cocokkan_lalu_serah_terima(self):
        """Alur lengkap: cocokkan, serah terima, lalu hitung jumlah status."""
        daftar = buat_contoh()
        daftar.cocokkan(3, 1)

        self.assertEqual(daftar.cari_by_id(1).tahap, COCOK)
        self.assertEqual(daftar.cari_by_id(3).tahap, COCOK)
        self.assertEqual(daftar.cari_by_id(1).id_terkait, 3)

        daftar.serah_terima(1)
        self.assertEqual(daftar.cari_by_id(1).tahap, SELESAI)
        self.assertEqual(daftar.cari_by_id(3).tahap, SELESAI)

        status = hitung_status(*daftar.data)
        self.assertEqual(
            status,
            {
                "Sudah Diterima": 1,
                "Belum Ditemukan": 1,
                "Sudah Diserahkan": 1,
            },
        )

    def test_input_tidak_valid(self):
        """Isian kosong dan pencocokan dengan jenis terbalik ditolak dengan ValueError."""
        daftar = buat_contoh()

        with self.assertRaises(ValueError):
            daftar.laporkan(BarangHilang, "", "x", "y", "z", "w")

        with self.assertRaises(ValueError):
            daftar.cocokkan(1, 3)

    def test_batalkan_dan_tutup_laporan(self):
        """Pembatalan mengembalikan laporan ke AKTIF; laporan hilang bisa ditutup."""
        daftar = buat_contoh()
        daftar.cocokkan(3, 1)
        daftar.batalkan(1)

        self.assertEqual(daftar.cari_by_id(1).tahap, AKTIF)
        self.assertEqual(daftar.cari_by_id(3).tahap, AKTIF)
        self.assertEqual(daftar.cari_by_id(1).id_terkait, 0)
        self.assertEqual(daftar.cari_by_id(3).id_terkait, 0)

        daftar.tutup(2)
        self.assertEqual(daftar.cari_by_id(2).tahap, DITUTUP)

    def test_simpan_dan_muat_ulang(self):
        """Data yang disimpan ke file bisa dimuat ulang dengan isi yang sama."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data.json")
            daftar = DaftarBarang(path)

            daftar.laporkan(
                BarangTemuan,
                "Payung",
                "Merah",
                "Aula",
                "Budi",
                "Satpam",
            )

            hasil_muat_ulang = DaftarBarang(path)
            barang = hasil_muat_ulang.cari_by_id(1)

            self.assertEqual(barang.detail["Nama penemu"], "Budi")
            self.assertIsNone(hasil_muat_ulang.peringatan)

    def test_detail_disimpan_dengan_nama_kolom(self):
        """Kolom detail disimpan ke JSON sebagai dict lengkap dengan nama kolom."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data.json")
            daftar = DaftarBarang(path)
            daftar.laporkan(
                BarangHilang,
                "Dompet",
                "Hitam",
                "Kantin",
                "Andi",
                "0812",
            )

            with open(path, encoding="utf-8") as file:
                isi = json.load(file)

            self.assertEqual(
                isi[0]["detail"],
                {"Nama pelapor": "Andi", "Kontak pelapor": "0812"},
            )

    def test_muat_format_lama_detail_berupa_daftar(self):
        """File format lama (detail berupa list) tetap bisa dimuat."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data.json")
            data_lama = [
                {
                    "jenis": "TEMUAN",
                    "id": 1,
                    "nama": "Payung",
                    "deskripsi": "Merah",
                    "lokasi": "Aula",
                    "detail": ["Budi", "Satpam"],
                }
            ]
            with open(path, "w", encoding="utf-8") as file:
                json.dump(data_lama, file)

            daftar = DaftarBarang(path)

            self.assertIsNone(daftar.peringatan)
            barang = daftar.cari_by_id(1)
            self.assertEqual(barang.detail["Nama penemu"], "Budi")
            self.assertEqual(barang.detail["Barang dititipkan di"], "Satpam")

    def test_file_rusak_tidak_crash(self):
        """File JSON rusak tidak membuat aplikasi crash dan memunculkan peringatan."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data.json")

            with open(path, "w", encoding="utf-8") as file:
                file.write("{bukan json")

            daftar = DaftarBarang(path)
            self.assertEqual(daftar.data, [])
            self.assertIsNotNone(daftar.peringatan)

    def test_file_belum_ada(self):
        """File yang belum ada dianggap data kosong tanpa peringatan."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "belum_ada.json")
            daftar = DaftarBarang(path)

            self.assertEqual(daftar.data, [])
            self.assertIsNone(daftar.peringatan)


if __name__ == "__main__":
    unittest.main()
