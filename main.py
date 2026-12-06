"""Titik masuk aplikasi Lost and Found Kampus.

Jalankan dengan: python main.py
"""

import tkinter as tk

from lostfoundkampus.services import DaftarBarang
from lostfoundkampus.ui import AplikasiUI


def main():
    """Membuat jendela Tkinter, memuat data laporan, lalu menjalankan UI."""
    root = tk.Tk()
    daftar = DaftarBarang("data_laporan.json")
    AplikasiUI(root, daftar)
    root.mainloop()


if __name__ == "__main__":
    main()
