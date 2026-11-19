from datetime import date


# Angka ini dipakai program untuk membedakan tahap laporan.
AKTIF = 0
COCOK = 1
SELESAI = 2
DITUTUP = 3


class Barang:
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
        self.id = id
        self.nama = nama
        self.deskripsi = deskripsi
        self.lokasi = lokasi
        self.tanggal = tanggal if tanggal else date.today().isoformat()
        self.tahap = tahap
        self.id_terkait = id_terkait

        # Pasangkan nama kolom tambahan dengan nilai yang dikirim lewat *extra.
        nama_kolom_tambahan = self.form[3:]
        if len(extra) != len(nama_kolom_tambahan):
            raise ValueError("Jumlah data tambahan laporan tidak sesuai.")

        self.detail = {}
        for i in range(len(nama_kolom_tambahan)):
            nama_kolom = nama_kolom_tambahan[i]
            nilai_kolom = extra[i]
            self.detail[nama_kolom] = nilai_kolom

    @property
    def status(self):
        return self.label[self.tahap]

    def info(self):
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
        return {
            "jenis": self.jenis,
            "id": self.id,
            "nama": self.nama,
            "deskripsi": self.deskripsi,
            "lokasi": self.lokasi,
            "detail": list(self.detail.values()),
            "tanggal": self.tanggal,
            "tahap": self.tahap,
            "id_terkait": self.id_terkait,
        }


class BarangHilang(Barang):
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
    jenis = data["jenis"]

    # Pilih cetakan objek berdasarkan jenis yang tersimpan di file.
    if jenis == "HILANG":
        kelas = BarangHilang
    elif jenis == "TEMUAN":
        kelas = BarangTemuan
    else:
        raise ValueError(f"Jenis laporan '{jenis}' tidak dikenal.")

    detail = data.get("detail", [])
    if not isinstance(detail, list):
        raise ValueError("Data detail laporan harus berupa daftar.")

    jumlah_detail = len(kelas.form) - 3
    if len(detail) != jumlah_detail:
        raise ValueError("Jumlah data khusus laporan tidak sesuai.")

    return kelas(
        data["id"],
        data["nama"],
        data["deskripsi"],
        data["lokasi"],
        *detail,
        tanggal=data.get("tanggal"),
        tahap=data.get("tahap", AKTIF),
        id_terkait=data.get("id_terkait", 0),
    )
