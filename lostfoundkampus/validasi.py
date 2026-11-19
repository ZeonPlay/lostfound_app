def wajib_isi(**kolom):
    for nama, nilai in kolom.items():
        if nilai is None or str(nilai).strip() == "":
            raise ValueError(f"Kolom '{nama}' wajib diisi.")


def validasi_id(teks, nama="ID"):
    teks = teks.strip()

    if teks == "":
        raise ValueError(f"Kolom {nama} belum diisi.")

    # Coba ubah teks menjadi angka. Jika gagal, tampilkan pesan yang mudah dipahami.
    try:
        angka = int(teks)
    except ValueError:
        raise ValueError(f"{nama} harus berupa angka bulat lebih dari 0.")

    if angka <= 0:
        raise ValueError(f"{nama} harus berupa angka bulat lebih dari 0.")

    return angka
