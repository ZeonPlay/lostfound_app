"""Membaca dan menulis data laporan ke file JSON."""

import json


def simpan(path, data):
    """Menulis data ke file JSON memakai mode 'w' (isi lama ditimpa).

    Args:
        path: lokasi file.
        data: list dict laporan.
    """
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def muat(path):
    """Membaca data laporan dari file JSON memakai mode 'r'.

    Returns:
        Tuple (data, pesan). data berupa list; pesan berisi peringatan
        jika file rusak atau tidak bisa dibaca, atau None jika aman.
        Fungsi ini tidak pernah melempar error agar UI tidak crash.
    """
    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, list):
            raise ValueError("Isi file bukan daftar laporan.")

        return data, None

    except FileNotFoundError:
        # Wajar saat aplikasi baru pertama kali dijalankan.
        return [], None

    except ValueError as error:
        # Termasuk JSON yang formatnya rusak atau isi file bukan daftar.
        pesan = f"File data rusak ({error}). Aplikasi dimulai dengan data kosong."
        return [], pesan

    except OSError as error:
        # Misalnya file tidak bisa dibaca karena izin akses.
        pesan = f"File data tidak dapat dibaca ({error}). Aplikasi dimulai dengan data kosong."
        return [], pesan
