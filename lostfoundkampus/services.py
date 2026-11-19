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
    daftar = list(data)

    def bagi_dan_urutkan(bagian):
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
    hasil = {}

    for item in barang:
        status = item.status

        if status in hasil:
            hasil[status] += 1
        else:
            hasil[status] = 1

    return hasil


class DaftarBarang:
    def __init__(self, path=None):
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
        if self.path:
            data_siap_simpan = []

            for barang in self.data:
                data_siap_simpan.append(barang.to_dict())

            simpan(self.path, data_siap_simpan)

    def laporkan(self, kelas, *nilai):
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
        kunci = str(kunci).lower().strip()
        hasil = []

        # Jika isian berupa angka, anggap pengguna sedang mencari ID persis.
        id_dicari = None
        try:
            id_dicari = int(kunci)
        except ValueError:
            id_dicari = None

        if id_dicari is not None:
            barang = self.cari_by_id(id_dicari)
            if barang is not None:
                hasil.append(barang)
        else:
            # Untuk teks biasa, periksa setiap laporan satu per satu.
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

                ditemukan = False
                for teks in teks_barang:
                    if kunci in str(teks).lower():
                        ditemukan = True
                        break

                if ditemukan:
                    hasil.append(barang)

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

    def cari_by_id(self, id):
        return cari_biner(self.data, id)

    def _ambil(self, id, kelas=Barang):
        barang = self.cari_by_id(id)

        if barang is None:
            raise ValueError("ID tidak ditemukan.")

        if not isinstance(barang, kelas):
            raise ValueError(
                f"ID {id} bukan laporan {kelas.jenis.lower()}."
            )

        return barang

    def cocokkan(self, id_temuan, id_hilang):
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
        barang = self._ambil(id, BarangHilang)

        if barang.tahap != AKTIF:
            raise ValueError(
                "Laporan ini sudah dicocokkan, selesai, atau sudah ditutup."
            )

        barang.tahap = DITUTUP
        self.simpan()
        return f"Laporan hilang ID {barang.id} ditutup: {barang.status}"
