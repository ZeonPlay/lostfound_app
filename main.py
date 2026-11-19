import tkinter as tk

from lostfoundkampus.services import DaftarBarang
from lostfoundkampus.ui import AplikasiUI


def main():
    root = tk.Tk()
    daftar = DaftarBarang("data_laporan.json")
    AplikasiUI(root, daftar)
    root.mainloop()


if __name__ == "__main__":
    main()
