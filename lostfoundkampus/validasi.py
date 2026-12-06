"""Fungsi validasi isian dari pengguna."""

def wajib_isi(**kolom):
    """Memastikan semua kolom terisi.

    Args:
        **kolom: pasangan nama kolom dan nilainya.

    Raises:
        ValueError: jika ada kolom yang kosong.
    """
    for nama, nilai in kolom.items():
        if nilai is None or str(nilai).strip() == "":
            raise ValueError(f"Kolom '{nama}' wajib diisi.")


def validasi_id(teks, nama="ID"):
    """Mengubah teks isian ID menjadi angka bulat positif.

    Args:
        teks: isian dari kolom input.
        nama: nama kolom untuk pesan error.

    Returns:
        ID dalam bentuk int.

    Raises:
        ValueError: jika kosong, bukan angka, atau tidak lebih dari 0.
    """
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
