import tkinter as tk  # library GUI bawaan Python
from tkinter import ttk, messagebox  # ttk: Notebook/Treeview/Combobox; messagebox: dialog

from .models import BarangHilang, BarangTemuan
from .services import hitung_status, urutkan
from .validasi import validasi_id

# Kolom tabel -> fungsi (lambda) pengambil nilai untuk pengurutan
KOLOM = {
    "ID": lambda b: b.id,
    "Jenis": lambda b: b.jenis,
    "Nama": lambda b: b.nama.lower(),
    "Lokasi": lambda b: b.lokasi.lower(),
    "Tanggal": lambda b: b.tanggal,
    "Status": lambda b: b.status,
    "Terkait ID": lambda b: b.id_terkait,
}


class AplikasiUI:
    def __init__(self, root, daftar):
        self.daftar = daftar
        self.urut_kolom, self.terbalik = "ID", False
        root.title("Lost and Found Kampus")
        root.geometry("900x640")
        ttk.Label(root, text="LOST AND FOUND KAMPUS", font=("", 16, "bold")).pack(pady=8)
        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        tabs.add(self._form(tabs, BarangHilang), text="Lapor Barang Hilang")
        tabs.add(self._form(tabs, BarangTemuan), text="Lapor Barang Temuan")
        tabs.add(self._panel(tabs), text="Daftar & Proses Laporan")
        self.refresh()
        if daftar.peringatan:  # file data rusak: beri tahu, jangan crash
            messagebox.showwarning("Data Bermasalah", daftar.peringatan)

    def _form(self, parent, kelas):
        frame = ttk.Frame(parent, padding=12)
        entries = []
        for i, label in enumerate(kelas.form):
            ttk.Label(frame, text=label).grid(row=i, column=0, sticky="w", pady=4)
            e = ttk.Entry(frame, width=50)
            e.grid(row=i, column=1, padx=10)
            entries.append(e)

        def bersih():
            for e in entries:
                e.delete(0, "end")

        def simpan():
            try:
                b = self.daftar.laporkan(kelas, *(e.get().strip() for e in entries))
            except ValueError as err:
                messagebox.showwarning("Data Belum Lengkap", str(err))
                return
            messagebox.showinfo("Berhasil", f"Laporan {kelas.jenis.lower()} dicatat dengan ID {b.id}")
            bersih()
            self.refresh()

        tombol = ttk.Frame(frame)
        tombol.grid(row=len(entries), column=1, sticky="w", pady=8)
        ttk.Button(tombol, text="Simpan Laporan", command=simpan).pack(side="left", padx=(0, 8))
        ttk.Button(tombol, text="Bersihkan", command=bersih).pack(side="left")
        return frame

    def _panel(self, parent):
        panel = ttk.Frame(parent, padding=12)
        self.var_cari, self.var_jenis = tk.StringVar(), tk.StringVar(value="Semua Jenis")

        atas = ttk.Frame(panel)
        atas.pack(fill="x")
        ttk.Label(atas, text="Kata kunci:").pack(side="left")
        kolom_cari = ttk.Entry(atas, textvariable=self.var_cari)
        kolom_cari.pack(side="left", fill="x", expand=True, padx=6)
        kolom_cari.bind("<Return>", lambda _: self.refresh())
        ttk.Label(atas, text="Jenis:").pack(side="left")
        cb = ttk.Combobox(atas, textvariable=self.var_jenis, state="readonly", width=12,
                          values=["Semua Jenis", "HILANG", "TEMUAN"])
        cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", lambda _: self.refresh())
        ttk.Button(atas, text="Cari", command=self.refresh).pack(side="left")
        ttk.Button(atas, text="Tampilkan Semua", command=self._reset).pack(side="left", padx=6)

        self.tabel = ttk.Treeview(panel, columns=list(KOLOM), show="headings", selectmode="browse")
        for k in KOLOM:
            self.tabel.heading(k, text=k, command=lambda k=k: self.urut(k))  # klik = urutkan
            self.tabel.column(k, width=50 if k in ("ID", "Terkait ID") else 120)
        self.tabel.pack(fill="both", expand=True, pady=8)
        self.tabel.bind("<<TreeviewSelect>>", self._detail)

        self.var_ringkas = tk.StringVar()
        ttk.Label(panel, textvariable=self.var_ringkas).pack(anchor="w")
        self.teks_detail = tk.Text(panel, height=7, state="disabled")
        self.teks_detail.pack(fill="x")

        self.e_temuan, self.e_hilang, self.e_laporan = (ttk.Entry(panel, width=10) for _ in range(3))
        b1 = ttk.Frame(panel)
        b1.pack(fill="x", pady=(8, 0))
        ttk.Label(b1, text="Cocokkan: ID temuan").pack(side="left")
        self.e_temuan = ttk.Entry(b1, width=10)  # induknya b1, bukan panel
        self.e_temuan.pack(side="left", padx=6)
        ttk.Label(b1, text="ID hilang").pack(side="left")
        self.e_hilang = ttk.Entry(b1, width=10)
        self.e_hilang.pack(side="left", padx=6)
        ttk.Button(b1, text="Cocokkan", command=lambda: self._aksi(
            self.daftar.cocokkan, (self.e_temuan, "ID temuan"), (self.e_hilang, "ID hilang"))
        ).pack(side="left")

        b2 = ttk.Frame(panel)
        b2.pack(fill="x", pady=6)
        ttk.Label(b2, text="Proses: ID laporan").pack(side="left")
        self.e_laporan = ttk.Entry(b2, width=10)
        self.e_laporan.pack(side="left", padx=6)
        for teks, fn in [("Serah Terima", self.daftar.serah_terima),
                         ("Batalkan Kecocokan", self.daftar.batalkan),
                         ("Tutup Laporan Hilang", self.daftar.tutup)]:
            ttk.Button(b2, text=teks, command=lambda f=fn: self._aksi(
                f, (self.e_laporan, "ID laporan"))).pack(side="left", padx=4)
        return panel

    def _reset(self):
        self.var_cari.set("")
        self.var_jenis.set("Semua Jenis")
        self.refresh()

    def urut(self, kolom):
        self.terbalik = not self.terbalik if kolom == self.urut_kolom else False
        self.urut_kolom = kolom
        self.refresh()

    def _aksi(self, fn, *entries):
        try:
            pesan = fn(*(validasi_id(e.get(), nama) for e, nama in entries))
        except ValueError as err:
            messagebox.showwarning("Gagal", str(err))
            return
        messagebox.showinfo("Berhasil", pesan)
        self.refresh()

    def _detail(self, _=None):
        sel = self.tabel.selection()
        b = self.daftar.cari_by_id(int(sel[0])) if sel else None
        self.teks_detail.config(state="normal")
        self.teks_detail.delete("1.0", "end")
        if b:
            self.teks_detail.insert("1.0", b.info())
            self.e_laporan.delete(0, "end")
            self.e_laporan.insert(0, b.id)
        self.teks_detail.config(state="disabled")

    def refresh(self):
        jenis = self.var_jenis.get()
        filter = {} if jenis == "Semua Jenis" else {"jenis": jenis}
        hasil = urutkan(self.daftar.cari(self.var_cari.get().strip(), **filter),
                        kunci=KOLOM[self.urut_kolom], terbalik=self.terbalik)
        self.tabel.delete(*self.tabel.get_children())
        for b in hasil:
            self.tabel.insert("", "end", iid=str(b.id), values=(
                b.id, b.jenis, b.nama, b.lokasi, b.tanggal, b.status, b.id_terkait or "-"))
        status = ", ".join(f"{k}: {v}" for k, v in hitung_status(*self.daftar.data).items())
        self.var_ringkas.set(f"Tampil {len(hasil)} dari {len(self.daftar.data)} laporan. {status}")
        self._detail()
