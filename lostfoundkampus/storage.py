import json  # json: mengubah list-of-dict <-> teks agar tersimpan permanen


def simpan(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def muat(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("isi file bukan daftar laporan")
        return data, None
    except FileNotFoundError:  # pertama kali dijalankan: wajar, mulai kosong
        return [], None
    except ValueError as e:  # JSONDecodeError adalah turunan ValueError
        return [], f"File data rusak ({e}). Aplikasi dimulai dengan data kosong."
