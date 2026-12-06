"""Logika pengolahan data laporan: sorting, searching, dan proses laporan.

Modul ini tidak bergantung pada UI sehingga bisa diuji dengan unittest.
"""

from .models import (
    AKTIF,
    COCOK,
    SELESAI,
    DITUTUP,
    Barang,
    BarangHilang,
    BarangTemuan,
    dari_dict,
)
from .storage import muat, simpan
from .validasi import wajib_isi


def urutkan(data, kunci=lambda barang: barang.id, terbalik=False):
    """Mengurutkan data dengan algoritma Merge Sort.

    Args:
        data: kumpulan objek yang akan diurutkan (tidak diubah).
        kunci: fungsi (biasanya lambda) yang mengambil nilai pembanding dari objek.
        terbalik: True untuk urutan menurun.

    Returns:
        List baru yang sudah terurut.
    """
    daftar = list(data)

    def bagi_dan_urutkan(bagian):
        """Inti Merge Sort: bagi list menjadi dua, urutkan masing-masing
        secara rekursif, lalu gabungkan keduanya secara berurutan.

        Ditulis di dalam urutkan() agar bisa langsung memakai parameter kunci
        tanpa harus dikirim ulang di setiap pemanggilan rekursif.
        """
        if len(bagian) <= 1:
            return bagian

        tengah = len(bagian) // 2
        kiri = bagi_dan_urutkan(bagian[:tengah])
        kanan = bagi_dan_urutkan(bagian[tengah:])

        hasil_gabung = []
        i = 0
        j = 0

        # Ambil nilai terkecil dari bagian kiri atau kanan sampai salah satunya habis.
        while i < len(kiri) and j < len(kanan):
            if kunci(kiri[i]) <= kunci(kanan[j]):
                hasil_gabung.append(kiri[i])
                i += 1
            else:
                hasil_gabung.append(kanan[j])
                j += 1

        # Masukkan sisa data yang belum ikut digabung.
        while i < len(kiri):
            hasil_gabung.append(kiri[i])
            i += 1

        while j < len(kanan):
            hasil_gabung.append(kanan[j])
            j += 1

        return hasil_gabung

    hasil = bagi_dan_urutkan(daftar)

    if terbalik:
        hasil.reverse()

    return hasil


def cari_biner(data, id):
    """Mencari laporan berdasarkan ID dengan algoritma Binary Search.

    Syarat: data harus sudah terurut naik berdasarkan ID.

    Returns:
        Objek laporan jika ditemukan, atau None.
    """
    kiri = 0
    kanan = len(data) - 1

    while kiri <= kanan:
        tengah = (kiri + kanan) // 2
        id_tengah = data[tengah].id

        if id_tengah == id:
            return data[tengah]
        elif id_tengah < id:
            kiri = tengah + 1
        else:
            kanan = tengah - 1

    return None


def hitung_status(*barang):
    """Menghitung jumlah laporan untuk setiap status.

    Args:
        *barang: objek-objek laporan yang akan dihitung.

    Returns:
        Dict berisi nama status dan jumlahnya, misalnya {"Belum Ditemukan": 2}.
    """
    hasil = {}

    for item in barang:
        status = item.status

        if status in hasil:
            hasil[status] += 1
        else:
            hasil[status] = 1

    return hasil


class DaftarBarang:
    """Mengelola seluruh laporan: menambah, mencari, memproses, dan menyimpan.

    Atribut:
        path: lokasi file JSON, None berarti data tidak disimpan ke file.
        data: list laporan yang selalu terurut berdasarkan ID.
        peringatan: pesan jika file data bermasalah saat dimuat, atau None.
    """
    def __init__(self, path=None):
        """Membuat daftar laporan dan memuat data dari file jika path diberikan.

        Jika isi file tidak valid, aplikasi tetap berjalan dengan data kosong
        dan pesan disimpan di atribut peringatan.
        """
        self.path = path
        self.peringatan = None
        self.data = []

        if path:
            data_mentah, self.peringatan = muat(path)

            try:
                for item in data_mentah:
                    barang = dari_dict(item)
                    self.data.append(barang)

                # Data internal harus selalu urut ID untuk Binary Search.
                self.data = urutkan(self.data, kunci=lambda barang: barang.id)

            except (KeyError, TypeError, ValueError) as error:
                self.data = []
                self.peringatan = (
                    f"Isi file data tidak valid ({error}). "
                    "Aplikasi dimulai dengan data kosong."
                )

    def simpan(self):
        """Menyimpan seluruh laporan ke file JSON (jika path diberikan)."""
        if self.path:
            data_siap_simpan = []

            for barang in self.data:
                data_siap_simpan.append(barang.to_dict())

            simpan(self.path, data_siap_simpan)

    def laporkan(self, kelas, *nilai):
        """Menambahkan laporan baru lalu menyimpannya ke file.

        Args:
            kelas: BarangHilang atau BarangTemuan.
            *nilai: isian formulir, urutannya sama dengan kelas.form.

        Returns:
            Objek laporan yang baru dibuat.

        Raises:
            ValueError: jika jenis laporan salah, jumlah isian salah,
                atau ada kolom yang kosong.
            OSError: jika file gagal disimpan (laporan dibatalkan).
        """
        if kelas not in (BarangHilang, BarangTemuan):
            raise ValueError("Jenis laporan tidak dikenal.")

        if len(nilai) != len(kelas.form):
            raise ValueError("Jumlah isian tidak sesuai.")

        # zip memasangkan nama kolom dengan nilai; ** mengirimnya sebagai keyword.
        data_formulir = dict(zip(kelas.form, nilai))
        wajib_isi(**data_formulir)

        id_baru = 1
        for barang_lama in self.data:
            if barang_lama.id >= id_baru:
                id_baru = barang_lama.id + 1

        barang = kelas(id_baru, *nilai)
        assert isinstance(barang, Barang)

        self.data.append(barang)

        try:
            self.simpan()
        except OSError:
            # Jika gagal disimpan, batalkan penambahan di memori.
            self.data.pop()
            raise

        return barang

    def cari(self, kunci="", **filters):
        """Mencari laporan dengan kata kunci lalu menyaringnya dengan filter.

        Kata kunci berupa angka dianggap ID dan dicari persis;
        selain itu dicari sebagai potongan teks di semua kolom.

        Args:
            kunci: kata kunci pencarian. Kosong berarti semua laporan.
            **filters: saringan atribut, misalnya jenis="HILANG".

        Returns:
            List laporan yang cocok.

        Raises:
            ValueError: jika nama filter tidak dikenal.
        """
        kunci = str(kunci).lower().strip()

        if kunci.isdecimal():
            hasil = self._cari_berdasarkan_id(int(kunci))
        else:
            hasil = self._cari_berdasarkan_teks(kunci)

        # Saring hasil berdasarkan atribut yang dikirim dengan **filters.
        atribut_yang_diizinkan = {
            "id",
            "jenis",
            "nama",
            "deskripsi",
            "lokasi",
            "tanggal",
            "tahap",
            "id_terkait",
        }

        for atribut, nilai in filters.items():
            if atribut not in atribut_yang_diizinkan:
                raise ValueError(f"Filter '{atribut}' tidak dikenal.")

            hasil_saringan = []
            for barang in hasil:
                if getattr(barang, atribut) == nilai:
                    hasil_saringan.append(barang)

            hasil = hasil_saringan

        return hasil

    def _cari_berdasarkan_id(self, id):
        """Mengembalikan list berisi satu laporan dengan ID tersebut, atau list kosong."""
        barang = self.cari_by_id(id)
        if barang is None:
            return []
        return [barang]

    def _cari_berdasarkan_teks(self, kunci):
        """Pencarian linear: mengembalikan laporan yang salah satu kolomnya
        mengandung kata kunci (tidak membedakan huruf besar/kecil).
        """
        hasil = []

        for barang in self.data:
            teks_barang = [
                barang.jenis,
                barang.nama,
                barang.deskripsi,
                barang.lokasi,
            ]

            # Detail tambahan juga boleh dicari, misalnya nama pelapor.
            for nilai_detail in barang.detail.values():
                teks_barang.append(str(nilai_detail))

            for teks in teks_barang:
                if kunci in str(teks).lower():
                    hasil.append(barang)
                    break

        return hasil

    def cari_by_id(self, id):
        """Mencari satu laporan berdasarkan ID memakai Binary Search."""
        return cari_biner(self.data, id)

    def _ambil(self, id, kelas=Barang):
        """Mengambil laporan berdasarkan ID dan memastikan jenisnya sesuai.

        Args:
            id: ID laporan.
            kelas: jenis laporan yang diharapkan, default semua jenis (Barang).

        Raises:
            ValueError: jika ID tidak ada atau jenis laporannya tidak sesuai.
        """
        barang = self.cari_by_id(id)

        if barang is None:
            raise ValueError("ID tidak ditemukan.")

        if not isinstance(barang, kelas):
            raise ValueError(
                f"ID {id} bukan laporan {kelas.jenis.lower()}."
            )

        return barang

    def cocokkan(self, id_temuan, id_hilang):
        """Memasangkan laporan temuan dengan laporan hilang.

        Kedua laporan harus berstatus AKTIF. Setelah dicocokkan, keduanya
        berstatus COCOK dan saling menyimpan ID pasangannya.

        Returns:
            Pesan keberhasilan untuk ditampilkan di UI.
        """
        temuan = self._ambil(id_temuan, BarangTemuan)
        hilang = self._ambil(id_hilang, BarangHilang)

        if temuan.tahap != AKTIF or hilang.tahap != AKTIF:
            raise ValueError("Kedua laporan harus berstatus aktif.")

        temuan.tahap = COCOK
        hilang.tahap = COCOK
        temuan.id_terkait = hilang.id
        hilang.id_terkait = temuan.id

        self.simpan()
        return (
            f"Laporan temuan ID {temuan.id} dicocokkan "
            f"dengan laporan hilang ID {hilang.id}."
        )

    def serah_terima(self, id):
        """Menyelesaikan laporan yang sudah dicocokkan (barang sudah diserahkan).

        Laporan dan pasangannya diubah ke tahap SELESAI.

        Returns:
            Pesan keberhasilan beserta status akhir kedua laporan.
        """
        barang = self._ambil(id)

        if barang.tahap != COCOK:
            raise ValueError(
                "Laporan ini belum dicocokkan. Lakukan pencocokan dulu."
            )

        pasangan = self.cari_by_id(barang.id_terkait)
        if pasangan is None or pasangan.tahap != COCOK:
            raise ValueError(
                "Data pasangan tidak valid, serah terima dibatalkan."
            )

        barang.tahap = SELESAI
        pasangan.tahap = SELESAI
        self.simpan()

        return (
            f"Serah terima berhasil.\n"
            f"Laporan ID {barang.id}: {barang.status}\n"
            f"Laporan ID {pasangan.id}: {pasangan.status}"
        )

    def batalkan(self, id):
        """Membatalkan pencocokan sehingga kedua laporan kembali AKTIF.

        Returns:
            Pesan keberhasilan untuk ditampilkan di UI.
        """
        barang = self._ambil(id)

        if barang.tahap != COCOK:
            raise ValueError("Laporan ini tidak sedang dalam status cocok.")

        pasangan = self.cari_by_id(barang.id_terkait)
        if pasangan is None or pasangan.tahap != COCOK:
            raise ValueError("Data pasangan tidak valid, pembatalan gagal.")

        barang.tahap = AKTIF
        barang.id_terkait = 0
        pasangan.tahap = AKTIF
        pasangan.id_terkait = 0

        self.simpan()
        return "Kecocokan dibatalkan, kedua laporan kembali aktif."

    def tutup(self, id):
        """Menutup laporan hilang karena pemilik sudah menemukan barangnya sendiri.

        Hanya bisa untuk laporan hilang yang masih AKTIF.

        Returns:
            Pesan keberhasilan untuk ditampilkan di UI.
        """
        barang = self._ambil(id, BarangHilang)

        if barang.tahap != AKTIF:
            raise ValueError(
                "Laporan ini sudah dicocokkan, selesai, atau sudah ditutup."
            )

        barang.tahap = DITUTUP
        self.simpan()
        return f"Laporan hilang ID {barang.id} ditutup: {barang.status}"
