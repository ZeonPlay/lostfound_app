def wajib_isi(**kolom):
    for nama, nilai in kolom.items():
        if not str(nilai).strip():
            raise ValueError(f"Kolom '{nama}' wajib diisi.")


def validasi_id(teks, nama="ID"):
    teks = teks.strip()
    if not teks:
        raise ValueError(f"Kolom {nama} belum diisi.")
    if not teks.isdigit() or int(teks) == 0:
        raise ValueError(f"{nama} harus berupa angka bulat lebih dari 0.")
    return int(teks)
