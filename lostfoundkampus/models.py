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
        return cls.form[JUMLAH_KOLOM_DASAR:]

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
            # Disimpan lengkap dengan nama kolom agar tidak bergantung urutan.
            "detail": dict(self.detail),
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
