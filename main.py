import tkinter as tk

from lostfoundkampus.services import DaftarBarang
from lostfoundkampus.ui import AplikasiUI

if __name__ == "__main__":
    root = tk.Tk()
    AplikasiUI(root, DaftarBarang("data_laporan.json"))  # data tersimpan di data_laporan.json
    root.mainloop()
