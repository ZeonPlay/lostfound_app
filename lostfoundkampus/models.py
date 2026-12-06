"""Model data laporan barang hilang dan barang temuan.

Berisi konstanta tahap laporan, class Barang beserta turunannya,
serta fungsi dari_dict untuk membangun objek dari data JSON.
"""

from datetime import date


# Angka ini dipakai program untuk membedakan tahap laporan.
AKTIF = 0
COCOK = 1
SELESAI = 2
DITUTUP = 3

# Tiga kolom pertama setiap formulir selalu: nama, deskripsi, lokasi.
# Kolom sesudahnya berbeda per jenis laporan dan disimpan di atribut detail.
JUMLAH_KOLOM_DASAR = 3


class Barang:
    """Class dasar untuk satu laporan barang.

    Atribut class:
        jenis: kode jenis laporan ("HILANG" atau "TEMUAN" di class turunan).
        form: label kolom formulir. Tiga pertama selalu nama, deskripsi, lokasi;
            sisanya kolom tambahan yang disimpan di atribut detail.
        label: teks status untuk setiap tahap (AKTIF, COCOK, SELESAI, DITUTUP).
    """
    jenis = "BARANG"
    form = ["Nama barang", "Deskripsi (ciri-ciri)", "Lokasi"]
    label = {
        AKTIF: "Aktif",
        COCOK: "Ada Kecocokan",
        SELESAI: "Selesai",
        DITUTUP: "Ditutup",
    }

    def __init__(
        self,
        id,
        nama,
        deskripsi,
        lokasi,
        *extra,
        tanggal=None,
        tahap=AKTIF,
        id_terkait=0,
    ):
        """Membuat objek laporan.

        Args:
            id: nomor unik laporan.
            nama, deskripsi, lokasi: tiga kolom dasar formulir.
            *extra: nilai kolom tambahan, urutannya sama dengan kolom_detail().
            tanggal: tanggal laporan (YYYY-MM-DD). Default hari ini.
            tahap: tahap laporan, default AKTIF.
            id_terkait: ID laporan pasangannya, 0 jika belum dicocokkan.

        Raises:
            ValueError: jika jumlah *extra tidak sama dengan jumlah kolom tambahan.
        """
        self.id = id
        self.nama = nama
        self.deskripsi = deskripsi
        self.lokasi = lokasi
        self.tanggal = tanggal if tanggal else date.today().isoformat()
        self.tahap = tahap
        self.id_terkait = id_terkait

        # Pasangkan nama kolom tambahan dengan nilai yang dikirim lewat *extra.
        nama_kolom_tambahan = self.kolom_detail()
        if len(extra) != len(nama_kolom_tambahan):
            raise ValueError("Jumlah data tambahan laporan tidak sesuai.")

        self.detail = {}
        for i in range(len(nama_kolom_tambahan)):
            nama_kolom = nama_kolom_tambahan[i]
            nilai_kolom = extra[i]
            self.detail[nama_kolom] = nilai_kolom

    @classmethod
    def kolom_detail(cls):
        """Mengembalikan nama kolom tambahan (kolom setelah tiga kolom dasar)."""
        return cls.form[JUMLAH_KOLOM_DASAR:]

    @property
    def status(self):
        """Teks status laporan sesuai tahap dan jenisnya, misalnya "Belum Ditemukan"."""
        return self.label[self.tahap]

    def info(self):
        """Mengembalikan semua data laporan sebagai teks rapi untuk panel detail UI."""
        baris = {
            "ID": self.id,
            "Jenis": self.jenis,
            "Nama": self.nama,
            "Deskripsi": self.deskripsi,
            "Lokasi": self.lokasi,
            "Tanggal": self.tanggal,
            "Status": self.status,
        }

        if self.id_terkait != 0:
            baris["Terkait ID"] = self.id_terkait

        for nama, nilai in self.detail.items():
            baris[nama] = nilai

        hasil = []
        for nama, nilai in baris.items():
            hasil.append(f"{nama:<12}: {nilai}")

        return "\n".join(hasil)

    def to_dict(self):
        """Mengubah objek menjadi dict agar bisa disimpan ke file JSON."""
        return {
            "jenis": self.jenis,
            "id": self.id,
            "nama": self.nama,
            "deskripsi": self.deskripsi,
            "lokasi": self.lokasi,
            # Disimpan lengkap dengan nama kolom agar tidak bergantung urutan.
            "detail": dict(self.detail),
            "tanggal": self.tanggal,
            "tahap": self.tahap,
            "id_terkait": self.id_terkait,
        }


class BarangHilang(Barang):
    """Laporan barang hilang yang dibuat oleh pemilik barang."""
    jenis = "HILANG"
    form = [
        "Nama barang",
        "Deskripsi (ciri-ciri)",
        "Perkiraan lokasi hilang",
        "Nama pelapor",
        "Kontak pelapor",
    ]
    label = {
        **Barang.label,
        AKTIF: "Belum Ditemukan",
        SELESAI: "Sudah Diterima",
        DITUTUP: "Ditemukan Sendiri",
    }


class BarangTemuan(Barang):
    """Laporan barang temuan yang dibuat oleh orang yang menemukan barang."""
    jenis = "TEMUAN"
    form = [
        "Nama barang",
        "Deskripsi (ciri-ciri)",
        "Lokasi ditemukan",
        "Nama penemu",
        "Barang dititipkan di",
    ]
    label = {
        **Barang.label,
        AKTIF: "Menunggu Pemilik",
        SELESAI: "Sudah Diserahkan",
    }


def dari_dict(data):
    """Membuat objek BarangHilang atau BarangTemuan dari dict hasil baca JSON.

    Mendukung dua format detail: dict (format sekarang) dan list (format lama).

    Raises:
        ValueError: jika jenis tidak dikenal atau data detail tidak lengkap.
        KeyError: jika kolom wajib seperti id atau nama tidak ada.
    """
    jenis = data["jenis"]

    # Pilih cetakan objek berdasarkan jenis yang tersimpan di file.
    if jenis == "HILANG":
        kelas = BarangHilang
    elif jenis == "TEMUAN":
        kelas = BarangTemuan
    else:
        raise ValueError(f"Jenis laporan '{jenis}' tidak dikenal.")

    kolom_detail = kelas.kolom_detail()
    detail = data.get("detail", {})

    # Format lama menyimpan detail sebagai daftar nilai yang urutannya
    # mengikuti formulir. Ubah dulu ke dict supaya bisa diproses sama.
    if isinstance(detail, list):
        if len(detail) != len(kolom_detail):
            raise ValueError("Jumlah data khusus laporan tidak sesuai.")
        detail = dict(zip(kolom_detail, detail))

    if not isinstance(detail, dict):
        raise ValueError("Data detail laporan harus berupa pasangan kolom-nilai.")

    nilai_detail = []
    for nama_kolom in kolom_detail:
        if nama_kolom not in detail:
            raise ValueError(f"Data detail '{nama_kolom}' tidak ada.")
        nilai_detail.append(detail[nama_kolom])

    return kelas(
        data["id"],
        data["nama"],
        data["deskripsi"],
        data["lokasi"],
        *nilai_detail,
        tanggal=data.get("tanggal"),
        tahap=data.get("tahap", AKTIF),
        id_terkait=data.get("id_terkait", 0),
    )
