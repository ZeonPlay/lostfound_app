from datetime import date  # date.today() dipakai untuk tanggal laporan

# Tahap laporan
AKTIF, COCOK, SELESAI, DITUTUP = range(4)


class Barang:
    jenis = "BARANG"
    form = ["Nama barang", "Deskripsi (ciri-ciri)", "Lokasi"]  # label kolom input
    label = {AKTIF: "Aktif", COCOK: "Ada Kecocokan", SELESAI: "Selesai", DITUTUP: "Ditutup"}

    def __init__(self, id, nama, deskripsi, lokasi, *extra,
                 tanggal=None, tahap=AKTIF, id_terkait=0):
        self.id, self.nama, self.deskripsi, self.lokasi = id, nama, deskripsi, lokasi
        self.tanggal = tanggal or date.today().isoformat()  # teks ISO agar mudah disimpan ke JSON
        self.tahap = tahap
        self.id_terkait = id_terkait
        self.detail = dict(zip(self.form[3:], extra))

    @property
    def status(self):
        return self.label[self.tahap]

    def info(self):
        baris = {"ID": self.id, "Jenis": self.jenis, "Nama": self.nama,
                 "Deskripsi": self.deskripsi, "Lokasi": self.lokasi,
                 "Tanggal": self.tanggal, "Status": self.status}
        if self.id_terkait:
            baris["Terkait ID"] = self.id_terkait
        baris.update(self.detail)
        return "\n".join(f"{k:<12}: {v}" for k, v in baris.items())

    def to_dict(self):
        return {"jenis": self.jenis, "id": self.id, "nama": self.nama,
                "deskripsi": self.deskripsi, "lokasi": self.lokasi,
                "detail": list(self.detail.values()), "tanggal": self.tanggal,
                "tahap": self.tahap, "id_terkait": self.id_terkait}


class BarangHilang(Barang):
    jenis = "HILANG"
    form = ["Nama barang", "Deskripsi (ciri-ciri)", "Perkiraan lokasi hilang",
            "Nama pelapor", "Kontak pelapor"]
    label = {**Barang.label, AKTIF: "Belum Ditemukan", SELESAI: "Sudah Diterima",
             DITUTUP: "Ditemukan Sendiri"}


class BarangTemuan(Barang):
    jenis = "TEMUAN"
    form = ["Nama barang", "Deskripsi (ciri-ciri)", "Lokasi ditemukan",
            "Nama penemu", "Barang dititipkan di"]
    label = {**Barang.label, AKTIF: "Menunggu Pemilik", SELESAI: "Sudah Diserahkan"}


def dari_dict(d):
    kelas = {k.jenis: k for k in (BarangHilang, BarangTemuan)}[d["jenis"]]
    if len(d["detail"]) != len(kelas.form) - 3:
        raise ValueError("jumlah data khusus laporan tidak sesuai")
    return kelas(d["id"], d["nama"], d["deskripsi"], d["lokasi"], *d["detail"],
                 tanggal=d["tanggal"], tahap=d["tahap"], id_terkait=d["id_terkait"])
