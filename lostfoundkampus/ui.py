"""Antarmuka pengguna (GUI) aplikasi memakai Tkinter."""

import tkinter as tk
from tkinter import ttk, messagebox

from .models import BarangHilang, BarangTemuan
from .services import hitung_status, urutkan
from .validasi import validasi_id


# Nama kolom dan cara mengambil nilai dari setiap objek laporan.
# lambda membuat fungsi kecil untuk tiap kolom tabel.
KOLOM = {
    "ID": lambda barang: barang.id,
    "Jenis": lambda barang: barang.jenis,
    "Nama": lambda barang: barang.nama.lower(),
    "Lokasi": lambda barang: barang.lokasi.lower(),
    "Tanggal": lambda barang: barang.tanggal,
    "Status": lambda barang: barang.status,
    "Terkait ID": lambda barang: barang.id_terkait,
}


class AplikasiUI:
    """Jendela utama aplikasi dengan tiga tab:
    lapor barang hilang, lapor barang temuan, serta daftar dan proses laporan.
    """
    def __init__(self, root, daftar):
        """Menyusun seluruh tampilan dan menampilkan data awal.

        Args:
            root: jendela utama Tkinter.
            daftar: objek DaftarBarang yang mengelola data.
        """
        self.daftar = daftar
        self.urut_kolom = "ID"
        self.terbalik = False

        root.title("Lost and Found Kampus")
        root.geometry("900x640")

        ttk.Label(
            root,
            text="LOST AND FOUND KAMPUS",
            font=("", 16, "bold"),
        ).pack(pady=8)

        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        tabs.add(self._form(tabs, BarangHilang), text="Lapor Barang Hilang")
        tabs.add(self._form(tabs, BarangTemuan), text="Lapor Barang Temuan")
        tabs.add(self._panel(tabs), text="Daftar & Proses Laporan")

        self.refresh()

        if daftar.peringatan:
            messagebox.showwarning("Data Bermasalah", daftar.peringatan)

    def _form(self, parent, kelas):
        """Membuat tab formulir laporan sesuai kolom di kelas.form.

        Args:
            parent: widget induk (Notebook).
            kelas: BarangHilang atau BarangTemuan.

        Returns:
            Frame berisi formulir.
        """
        frame = ttk.Frame(parent, padding=12)
        entries = []

        for nomor, label in enumerate(kelas.form):
            ttk.Label(frame, text=label).grid(
                row=nomor,
                column=0,
                sticky="w",
                pady=4,
            )

            entry = ttk.Entry(frame, width=50)
            entry.grid(row=nomor, column=1, padx=10)
            entries.append(entry)

        def bersih():
            """Mengosongkan semua kolom isian formulir.

            Ditulis di dalam _form() agar bisa langsung memakai list entries
            milik formulir ini.
            """
            for entry in entries:
                entry.delete(0, "end")

        def simpan_formulir():
            """Mengambil isian formulir, menyimpan laporan, lalu memperbarui tabel.

            Ditulis di dalam _form() agar tahu entries dan kelas milik formulir ini.
            Tampilkan peringatan jika isian tidak valid atau file gagal disimpan.
            """
            try:
                nilai = []
                for entry in entries:
                    nilai.append(entry.get().strip())

                barang = self.daftar.laporkan(kelas, *nilai)

            except (ValueError, OSError) as error:
                messagebox.showwarning("Laporan Gagal", str(error))
                return

            messagebox.showinfo(
                "Berhasil",
                f"Laporan {kelas.jenis.lower()} dicatat dengan ID {barang.id}",
            )
            bersih()
            self.refresh()

        tombol = ttk.Frame(frame)
        tombol.grid(row=len(entries), column=1, sticky="w", pady=8)

        ttk.Button(
            tombol,
            text="Simpan Laporan",
            command=simpan_formulir,
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            tombol,
            text="Bersihkan",
            command=bersih,
        ).pack(side="left")

        return frame

    def _panel(self, parent):
        """Membuat tab daftar laporan: pencarian, tabel, detail, dan tombol proses.

        Returns:
            Frame berisi panel daftar laporan.
        """
        panel = ttk.Frame(parent, padding=12)
        self.var_cari = tk.StringVar()
        self.var_jenis = tk.StringVar(value="Semua Jenis")

        atas = ttk.Frame(panel)
        atas.pack(fill="x")

        ttk.Label(atas, text="Kata kunci (ID/nama/jenis/lokasi):").pack(side="left")
        kolom_cari = ttk.Entry(atas, textvariable=self.var_cari)
        kolom_cari.pack(side="left", fill="x", expand=True, padx=6)
        kolom_cari.bind("<Return>", lambda _event: self.refresh())

        ttk.Label(atas, text="Jenis:").pack(side="left")
        pilihan_jenis = ttk.Combobox(
            atas,
            textvariable=self.var_jenis,
            state="readonly",
            width=12,
            values=["Semua Jenis", "HILANG", "TEMUAN"],
        )
        pilihan_jenis.pack(side="left", padx=6)
        pilihan_jenis.bind(
            "<<ComboboxSelected>>",
            lambda _event: self.refresh(),
        )

        ttk.Button(atas, text="Cari", command=self.refresh).pack(side="left")
        ttk.Button(
            atas,
            text="Tampilkan Semua",
            command=self._reset,
        ).pack(side="left", padx=6)

        self.tabel = ttk.Treeview(
            panel,
            columns=list(KOLOM),
            show="headings",
            selectmode="browse",
        )

        for kolom in KOLOM:
            # Klik judul kolom untuk mengganti kolom pengurutan.
            self.tabel.heading(
                kolom,
                text=kolom,
                command=lambda nama_kolom=kolom: self.urut(nama_kolom),
            )
            lebar = 50 if kolom in ("ID", "Terkait ID") else 120
            self.tabel.column(kolom, width=lebar)

        self.tabel.pack(fill="both", expand=True, pady=8)
        self.tabel.bind("<<TreeviewSelect>>", self._detail)

        self.var_ringkas = tk.StringVar()
        ttk.Label(panel, textvariable=self.var_ringkas).pack(anchor="w")

        self.teks_detail = tk.Text(panel, height=7, state="disabled")
        self.teks_detail.pack(fill="x")

        # Baris untuk memasangkan ID laporan temuan dan laporan kehilangan.
        baris_cocokkan = ttk.Frame(panel)
        baris_cocokkan.pack(fill="x", pady=(8, 0))

        ttk.Label(baris_cocokkan, text="Cocokkan: ID temuan").pack(side="left")
        self.e_temuan = ttk.Entry(baris_cocokkan, width=10)
        self.e_temuan.pack(side="left", padx=6)

        ttk.Label(baris_cocokkan, text="ID hilang").pack(side="left")
        self.e_hilang = ttk.Entry(baris_cocokkan, width=10)
        self.e_hilang.pack(side="left", padx=6)

        ttk.Button(
            baris_cocokkan,
            text="Cocokkan",
            command=lambda: self._aksi(
                self.daftar.cocokkan,
                (self.e_temuan, "ID temuan"),
                (self.e_hilang, "ID hilang"),
            ),
        ).pack(side="left")

        # Baris untuk proses serah terima, pembatalan, atau penutupan laporan.
        baris_proses = ttk.Frame(panel)
        baris_proses.pack(fill="x", pady=6)

        ttk.Label(baris_proses, text="Proses: ID laporan").pack(side="left")
        self.e_laporan = ttk.Entry(baris_proses, width=10)
        self.e_laporan.pack(side="left", padx=6)

        daftar_tombol = [
            ("Serah Terima", self.daftar.serah_terima),
            ("Batalkan Kecocokan", self.daftar.batalkan),
            ("Tutup Laporan Hilang", self.daftar.tutup),
        ]

        for teks_tombol, fungsi in daftar_tombol:
            ttk.Button(
                baris_proses,
                text=teks_tombol,
                command=lambda fn=fungsi: self._aksi(
                    fn,
                    (self.e_laporan, "ID laporan"),
                ),
            ).pack(side="left", padx=4)

        return panel

    def _reset(self):
        """Mengosongkan pencarian dan filter, lalu menampilkan semua laporan."""
        self.var_cari.set("")
        self.var_jenis.set("Semua Jenis")
        self.refresh()

    def urut(self, kolom):
        """Mengatur pengurutan saat judul kolom diklik.

        Klik kolom yang sama membalik arah urutan; klik kolom lain
        mengurutkan kolom tersebut secara menaik.
        """
        if kolom == self.urut_kolom:
            self.terbalik = not self.terbalik
        else:
            self.urut_kolom = kolom
            self.terbalik = False

        self.refresh()

    def _aksi(self, fungsi, *entries):
        """Menjalankan proses laporan (cocokkan, serah terima, dll.) dari tombol.

        Args:
            fungsi: method DaftarBarang yang dijalankan.
            *entries: pasangan (kolom input, nama kolom) berisi ID laporan.
        """
        try:
            daftar_id = []

            for entry, nama_kolom in entries:
                id_barang = validasi_id(entry.get(), nama_kolom)
                daftar_id.append(id_barang)

            pesan = fungsi(*daftar_id)

        except (ValueError, OSError) as error:
            messagebox.showwarning("Proses Gagal", str(error))
            return

        messagebox.showinfo("Berhasil", pesan)
        self.refresh()

    def _detail(self, _event=None):
        """Menampilkan detail laporan yang dipilih di tabel.

        ID laporan juga otomatis diisi ke kolom proses.
        """
        pilihan = self.tabel.selection()
        barang = None

        if pilihan:
            barang = self.daftar.cari_by_id(int(pilihan[0]))

        self.teks_detail.config(state="normal")
        self.teks_detail.delete("1.0", "end")

        if barang:
            self.teks_detail.insert("1.0", barang.info())
            self.e_laporan.delete(0, "end")
            self.e_laporan.insert(0, barang.id)

        self.teks_detail.config(state="disabled")

    def refresh(self):
        """Memperbarui isi tabel sesuai pencarian, filter, dan urutan terkini.

        Juga memperbarui ringkasan jumlah laporan per status.
        """
        jenis = self.var_jenis.get()
        filters = {}

        if jenis != "Semua Jenis":
            filters["jenis"] = jenis

        hasil = self.daftar.cari(self.var_cari.get().strip(), **filters)
        fungsi_kunci = KOLOM[self.urut_kolom]
        hasil = urutkan(
            hasil,
            kunci=fungsi_kunci,
            terbalik=self.terbalik,
        )

        # Hapus baris lama sebelum memasukkan hasil terbaru.
        semua_baris = self.tabel.get_children()
        for id_baris in semua_baris:
            self.tabel.delete(id_baris)

        for barang in hasil:
            self.tabel.insert(
                "",
                "end",
                iid=str(barang.id),
                values=(
                    barang.id,
                    barang.jenis,
                    barang.nama,
                    barang.lokasi,
                    barang.tanggal,
                    barang.status,
                    barang.id_terkait or "-",
                ),
            )

        ringkasan_status = hitung_status(*self.daftar.data)
        teks_status = ", ".join(
            f"{nama}: {jumlah}"
            for nama, jumlah in ringkasan_status.items()
        )

        self.var_ringkas.set(
            f"Tampil {len(hasil)} dari {len(self.daftar.data)} laporan. {teks_status}"
        )
        self._detail()
