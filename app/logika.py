"""Logika SmartBudget: murni perhitungan, tanpa print/input/Flet."""

STATUS_AMAN = "SANGAT AMAN"
STATUS_WASPADA = "WASPADA / PAS-PASAN"
STATUS_PERINGATAN = "PERINGATAN / MELEBIHI BATAS"
STATUS_BAHAYA = "BAHAYA / TRANSAKSI SANGAT TIDAK DISARANKAN"

PESAN_AMAN = ("Belanja disetujui. Pengeluaran Anda sangat hemat dan kondisi "
              "keuangan tetap sehat.")
PESAN_WASPADA = ("Belanja disetujui, tetapi kuota jatah harian Anda telah habis. "
                 "Harap hemat untuk sisa hari ini.")
PESAN_PERINGATAN = ("Peringatan: Belanja melebihi jatah harian! Anda harus "
                    "mengurangi anggaran belanja esok hari.")
PESAN_BAHAYA = ("Transaksi berisiko tinggi! Pengeluaran ini terlalu besar dan "
                "berisiko membuat uang Anda habis sebelum akhir bulan.")
PESAN_BAHAYA_3X = ("Transaksi berisiko tinggi! Pengeluaran ini terlalu besar "
                   "(lebih dari 3x jatah harian) dan berisiko membuat uang Anda "
                   "habis sebelum akhir bulan.")
PESAN_TAGIHAN_TERGANGGU = ("Transaksi berisiko tinggi! Belanja ini melebihi dana yang "
                           "tersisa setelah tagihan tetap, sehingga akan memakai uang "
                           "untuk tagihan Anda.")
PESAN_TAGIHAN_TIDAK_CUKUP = ("Saldo Anda belum cukup untuk menutup tagihan tetap bulanan. "
                             "Tunda belanja dan prioritaskan pembayaran tagihan.")


def hitung_jatah(sisa_saldo, sisa_hari, tagihan_tetap=0):
    """Kembalikan (dana_bebas, batas_harian). Dana bebas = saldo - tagihan tetap.

    Jika dana bebas <= 0, batas harian dianggap 0 (tidak ada jatah belanja)."""
    dana_bebas = sisa_saldo - tagihan_tetap
    batas_harian = dana_bebas / sisa_hari if dana_bebas > 0 else 0.0
    return dana_bebas, batas_harian


def nominal_maks_aman(sisa_saldo, sisa_hari, tagihan_tetap=0, belanja_hari_ini=0):
    """Belanja terbesar yang masih berstatus SANGAT AMAN (total hari ini <= 80% jatah)."""
    _, batas_harian = hitung_jatah(sisa_saldo, sisa_hari, tagihan_tetap)
    # dibulatkan ke bawah (rupiah utuh) supaya hasilnya tidak melewati batas 80%
    return float(max(0, int(batas_harian * 0.8 - belanja_hari_ini + 1e-6)))

def simulasi_dampak_belanja(
    sisa_saldo, sisa_hari, nominal_belanja, tagihan_tetap=0, belanja_hari_ini=0
):
    """Proyeksi dampak jika nominal_belanja jadi dilakukan terhadap hari ini & sisa hari."""
    dana_bebas, batas_harian = hitung_jatah(sisa_saldo, sisa_hari, tagihan_tetap)
    total_hari_ini = belanja_hari_ini + nominal_belanja
    sisa_jatah_hari_ini = batas_harian - total_hari_ini if batas_harian > 0 else 0.0
    dana_bebas_setelah = dana_bebas - nominal_belanja
    saldo_setelah = sisa_saldo - nominal_belanja

    hari_berikutnya = max(0, int(sisa_hari) - 1)
    if hari_berikutnya > 0 and dana_bebas > 0:
        jatah_berikutnya_sebelum = dana_bebas / hari_berikutnya
    else:
        jatah_berikutnya_sebelum = None

    if hari_berikutnya > 0 and dana_bebas_setelah > 0:
        jatah_berikutnya_sesudah = dana_bebas_setelah / hari_berikutnya
    elif hari_berikutnya > 0:
        jatah_berikutnya_sesudah = 0.0
    else:
        jatah_berikutnya_sesudah = None

    selisih_berikutnya = (
        jatah_berikutnya_sesudah - jatah_berikutnya_sebelum
        if jatah_berikutnya_sebelum is not None and jatah_berikutnya_sesudah is not None
        else None
    )

    return {
        "dana_bebas": dana_bebas,
        "batas_harian": batas_harian,
        "sisa_jatah_hari_ini": sisa_jatah_hari_ini,
        "saldo_setelah": saldo_setelah,
        "dana_bebas_setelah": dana_bebas_setelah,
        "hari_berikutnya": hari_berikutnya,
        "jatah_berikutnya_sebelum": jatah_berikutnya_sebelum,
        "jatah_berikutnya_sesudah": jatah_berikutnya_sesudah,
        "selisih_berikutnya": selisih_berikutnya,
    }

def cek_kelayakan(sisa_saldo, sisa_hari, nominal_belanja,
                  tagihan_tetap=0, belanja_hari_ini=0):
    
    dana_bebas, batas_harian = hitung_jatah(sisa_saldo, sisa_hari, tagihan_tetap)

    if dana_bebas <= 0:  # saldo habis untuk tagihan tetap
        return (0.0, float("inf"), STATUS_BAHAYA, PESAN_TAGIHAN_TIDAK_CUKUP)

    persentase_belanja = ((belanja_hari_ini + nominal_belanja) / batas_harian) * 100

    if persentase_belanja > 150 or nominal_belanja > dana_bebas:
        status_keputusan = STATUS_BAHAYA
        if nominal_belanja > dana_bebas and nominal_belanja <= sisa_saldo:
            pesan_saran = PESAN_TAGIHAN_TERGANGGU
        elif persentase_belanja > 300:
            pesan_saran = PESAN_BAHAYA_3X
        else:
            pesan_saran = PESAN_BAHAYA
    elif persentase_belanja <= 80:
        status_keputusan = STATUS_AMAN
        pesan_saran = PESAN_AMAN
    elif persentase_belanja <= 100:
        status_keputusan = STATUS_WASPADA
        pesan_saran = PESAN_WASPADA
    else:  # > 100 dan <= 150
        status_keputusan = STATUS_PERINGATAN
        pesan_saran = PESAN_PERINGATAN

    return batas_harian, persentase_belanja, status_keputusan, pesan_saran


# ---------------------------------------------------------------- fungsi bantu
def format_rupiah(nilai):
    """1500000 -> 'Rp 1.500.000'."""
    bulat = int(round(nilai))
    tanda = "-" if bulat < 0 else ""
    return f"{tanda}Rp {abs(bulat):,}".replace(",", ".")


def format_persen(nilai):
    """333.333 -> '333.33%'. Tak terhingga / kosong -> '-'."""
    if nilai is None or nilai in (float("inf"), float("-inf")):
        return "-"
    return f"{nilai:.2f}%"


def ubah_ke_angka(teks):
    """Terima '1500000', '1.500.000', 'Rp 1.500.000'. Gagal -> ValueError."""
    if isinstance(teks, (int, float)):
        return float(teks)
    bersih = str(teks).strip().lower().replace("rp", "").replace(" ", "")
    if not bersih:
        raise ValueError("kosong")
    if "," in bersih:  # koma desimal gaya Indonesia
        bersih = bersih.replace(".", "").replace(",", ".")
    else:
        bersih = bersih.replace(".", "")
    return float(bersih)


def validasi_input(nama, saldo, hari, nominal, tagihan="", hari_ini=""):
    """Kembalikan (sukses, galat_dict, nilai_dict). Setiap galat menjelaskan perbaikannya.

    tagihan dan hari_ini opsional: kosong dianggap 0, boleh 0, tidak boleh negatif."""
    galat, nilai = {}, {}

    nama = (nama or "").strip()
    if not nama:
        galat["nama"] = "Nama belum diisi. Ketik nama lengkap Anda."
    else:
        nilai["nama"] = nama

    def angka_positif(teks, kunci, label):
        try:
            angka = ubah_ke_angka(teks)
        except (ValueError, TypeError):
            galat[kunci] = f"{label} harus berupa angka, misalnya 1.500.000."
            return None
        if angka != angka or angka in (float("inf"), float("-inf")):
            galat[kunci] = f"{label} harus berupa angka yang valid."
            return None
        if angka <= 0:
            galat[kunci] = f"{label} harus lebih besar dari 0."
            return None
        return angka

    s = angka_positif(saldo, "saldo", "Sisa saldo")
    if s is not None:
        nilai["saldo"] = s

    try:
        h_angka = ubah_ke_angka(hari)
        if h_angka != int(h_angka):
            raise ValueError
        if h_angka <= 0:
            galat["hari"] = "Sisa hari harus lebih besar dari 0."
        else:
            nilai["hari"] = int(h_angka)
    except (ValueError, TypeError, OverflowError):
        galat["hari"] = "Sisa hari harus berupa bilangan bulat."

    n = angka_positif(nominal, "nominal", "Nominal belanja")
    if n is not None:
        nilai["nominal"] = n

    def angka_opsional(teks, kunci, label):
        if not str(teks if teks is not None else "").strip():
            nilai[kunci] = 0.0
            return
        try:
            angka = ubah_ke_angka(teks)
        except (ValueError, TypeError):
            galat[kunci] = f"{label} harus berupa angka, misalnya 500.000, atau kosongkan."
            return
        if angka != angka or angka in (float("inf"), float("-inf")):
            galat[kunci] = f"{label} harus berupa angka yang valid."
        elif angka < 0:
            galat[kunci] = f"{label} tidak boleh negatif."
        else:
            nilai[kunci] = angka

    angka_opsional(tagihan, "tagihan", "Tagihan tetap")
    angka_opsional(hari_ini, "hari_ini", "Belanja hari ini")

    return (not galat), galat, nilai


if __name__ == "__main__":
    kasus = [
        ("Skenario 1", 1_500_000, 15, 40_000, STATUS_AMAN, 40.0),
        ("Skenario 2", 600_000, 10, 200_000, STATUS_BAHAYA, 333.33),
        ("Batas 80%", 1_500_000, 15, 80_000, STATUS_AMAN, 80.0),
        ("80,001", 1_500_000, 15, 80_001, STATUS_WASPADA, None),
        ("Batas 100%", 1_500_000, 15, 100_000, STATUS_WASPADA, 100.0),
        ("100.001", 1_500_000, 15, 100_001, STATUS_PERINGATAN, None),
        ("Batas 150%", 1_500_000, 15, 150_000, STATUS_PERINGATAN, 150.0),
        ("150.001", 1_500_000, 15, 150_001, STATUS_BAHAYA, None),
        ("Nominal > saldo", 100_000, 1, 120_000, STATUS_BAHAYA, 120.0),
    ]
    gagal = 0
    for nama, s, h, n, status_harapan, persen_harapan in kasus:
        bh, p, st, ps = cek_kelayakan(s, h, n)
        ok = st == status_harapan
        if persen_harapan is not None:
            ok = ok and round(p, 2) == persen_harapan
        if nama == "Skenario 2":
            ok = ok and ps == PESAN_BAHAYA_3X and "lebih dari 3x" in ps
        if nama == "Skenario 1":
            ok = ok and ps == PESAN_AMAN
        print(f"[{'LOLOS' if ok else 'GAGAL'}] {nama}: {format_persen(p)} -> {st}")
        gagal += not ok

    # uji fitur baru (tagihan tetap, belanja hari ini, nominal maksimal aman)
    baru = [
        # saldo 1.500.000 - tagihan 600.000 = 900.000 / 15 hari = 60.000 per hari
        ("Tagihan: 48.000 = 80%", cek_kelayakan(1_500_000, 15, 48_000, 600_000)[2] == STATUS_AMAN),
        ("Tagihan: 48.001", cek_kelayakan(1_500_000, 15, 48_001, 600_000)[2] == STATUS_WASPADA),
        ("Tagihan menggeser status", cek_kelayakan(1_500_000, 15, 80_000, 600_000)[2] == STATUS_PERINGATAN),
        ("Nominal > dana bebas", cek_kelayakan(1_000_000, 10, 500_001, 500_000)[2] == STATUS_BAHAYA
         and cek_kelayakan(1_000_000, 10, 500_001, 500_000)[3] == PESAN_TAGIHAN_TERGANGGU),
        ("Tagihan >= saldo", cek_kelayakan(500_000, 10, 1, 500_000)
         == (0.0, float("inf"), STATUS_BAHAYA, PESAN_TAGIHAN_TIDAK_CUKUP)),
        ("Belanja hari ini 60% + 20%", cek_kelayakan(1_500_000, 15, 20_000, 0, 60_000)[2] == STATUS_AMAN),
        ("Belanja hari ini 60% + 21%", cek_kelayakan(1_500_000, 15, 21_000, 0, 60_000)[2] == STATUS_WASPADA),
        ("Belanja hari ini 100% + 1", cek_kelayakan(1_500_000, 15, 1, 0, 100_000)[2] == STATUS_PERINGATAN),
        ("Maks aman tanpa tambahan", nominal_maks_aman(1_500_000, 15) == 80_000),
        ("Maks aman dengan tagihan", round(nominal_maks_aman(1_500_000, 15, 600_000)) == 48_000),
        ("Maks aman setelah belanja", nominal_maks_aman(1_500_000, 15, 0, 30_000) == 50_000),
        ("Maks aman tidak negatif", nominal_maks_aman(1_500_000, 15, 0, 200_000) == 0),
        ("Maks aman nyata = AMAN", cek_kelayakan(1_500_000, 15, nominal_maks_aman(1_500_000, 15, 0, 30_000), 0, 30_000)[2] == STATUS_AMAN),
        ("Validasi opsional kosong", validasi_input("A", "100", "1", "5", "", "")[2]["tagihan"] == 0.0),
        ("Validasi tagihan negatif", validasi_input("A", "100", "1", "5", "-1", "")[0] is False),
        ("Validasi huruf di tagihan", validasi_input("A", "100", "1", "5", "abc", "")[0] is False),
        ("Validasi hari ini 0 boleh", validasi_input("A", "100", "1", "5", "0", "0")[0] is True),
        ("Format persen inf", format_persen(float("inf")) == "-"),
    ]
    for nama, ok in baru:
        print(f"[{'LOLOS' if ok else 'GAGAL'}] {nama}")
        gagal += not ok

    # uji fungsi bantu
    tambahan = [
        format_rupiah(1500000) == "Rp 1.500.000",
        format_persen(333.333) == "333.33%",
        ubah_ke_angka("1500000") == ubah_ke_angka("1.500.000") == ubah_ke_angka("Rp 1.500.000") == 1500000,
        validasi_input("", "1", "1", "1")[0] is False,
        validasi_input("A", "abc", "1", "1")[0] is False,
        validasi_input("A", "100", "1,5", "1")[1]["hari"] == "Sisa hari harus berupa bilangan bulat.",
        validasi_input("A", "0", "1", "1")[0] is False,
        validasi_input("A", "100", "0", "1")[0] is False,
        validasi_input("A", "100", "1", "-5")[0] is False,
        validasi_input("A", "100", "1", "5")[0] is True,
    ]
    for i, ok in enumerate(tambahan, 1):
        print(f"[{'LOLOS' if ok else 'GAGAL'}] Fungsi bantu #{i}")
        gagal += not ok
    print("\nSEMUA UJI LOLOS" if gagal == 0 else f"\n{gagal} UJI GAGAL")
    raise SystemExit(1 if gagal else 0)