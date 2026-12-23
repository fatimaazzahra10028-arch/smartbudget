"""Tanya SmartBudget: tanya-jawab berbasis aturan (if/elif) tanpa AI atau Flet."""

import math
import random
import re

from app import logika

PERTANYAAN_TANYA = [
    (1, "Kenapa statusnya seperti ini?"),
    (2, "Berapa belanja maksimal yang masih Sangat Aman?"),
    (3, "Apa dampaknya ke jatah hari-hari berikutnya?"),
    (4, "Apa yang sebaiknya saya lakukan?"),
]


def _ringkas_status(status):
    if status == logika.STATUS_AMAN:
        return "Sangat Aman"
    if status == logika.STATUS_WASPADA:
        return "Waspada / Pas-pasan"
    if status == logika.STATUS_PERINGATAN:
        return "Peringatan / Melebihi Batas"
    return "Bahaya / Transaksi Sangat Tidak Disarankan"


def jawab_pertanyaan(
    no_pertanyaan,
    sisa_saldo,
    sisa_hari,
    nominal_belanja,
    tagihan_tetap=0.0,
    belanja_hari_ini=0.0,
):
    """Kembalikan jawaban singkat berbasis aturan dari hasil pengecekan terakhir."""
    saldo = float(sisa_saldo)
    hari = int(sisa_hari)
    nominal = float(nominal_belanja)
    tagihan = float(tagihan_tetap or 0.0)
    sudah_hari_ini = float(belanja_hari_ini or 0.0)

    dana_bebas, batas_harian = logika.hitung_jatah(saldo, hari, tagihan)
    batas, persen, status, _ = logika.cek_kelayakan(
        saldo, hari, nominal, tagihan, sudah_hari_ini
    )
    maks_aman = logika.nominal_maks_aman(saldo, hari, tagihan, sudah_hari_ini)
    simulasi = logika.simulasi_dampak_belanja(
        saldo, hari, nominal, tagihan, sudah_hari_ini
    )

    dana_habis = dana_bebas <= 0
    hari_terakhir = hari <= 1
    persen_teks = logika.format_persen(persen) if math.isfinite(persen) else "tidak terhingga"
    total_hari_ini = sudah_hari_ini + nominal

    if no_pertanyaan == 1:
        if dana_habis:
            return (
                f"Statusnya {_ringkas_status(status)} karena dana bebas Anda "
                f"{logika.format_rupiah(dana_bebas)} (saldo {logika.format_rupiah(saldo)} "
                f"dikurangi tagihan {logika.format_rupiah(tagihan)}). Dana belum cukup "
                f"untuk menutup tagihan tetap sehingga batas harian {logika.format_rupiah(batas)}."
            )
        if nominal > dana_bebas and nominal <= saldo:
            return (
                f"Statusnya {_ringkas_status(status)} karena belanja "
                f"{logika.format_rupiah(nominal)} melebihi dana bebas "
                f"{logika.format_rupiah(dana_bebas)} (meski masih di bawah saldo "
                f"{logika.format_rupiah(saldo)}), sehingga akan mengganggu tagihan tetap "
                f"{logika.format_rupiah(tagihan)}."
            )
        if status == logika.STATUS_AMAN:
            return (
                f"Statusnya {_ringkas_status(status)} karena total belanja hari ini "
                f"{logika.format_rupiah(total_hari_ini)} ({persen_teks} dari batas harian "
                f"{logika.format_rupiah(batas)}) masih <= 80% jatah harian."
            )
        if status == logika.STATUS_WASPADA:
            return (
                f"Statusnya {_ringkas_status(status)} karena total belanja hari ini "
                f"{logika.format_rupiah(total_hari_ini)} ({persen_teks} dari batas harian "
                f"{logika.format_rupiah(batas)}) berada di rentang 80%–100%."
            )
        if status == logika.STATUS_PERINGATAN:
            return (
                f"Statusnya {_ringkas_status(status)} karena total belanja hari ini "
                f"{logika.format_rupiah(total_hari_ini)} ({persen_teks} dari batas harian "
                f"{logika.format_rupiah(batas)}) berada di rentang 100%–150%."
            )
        return (
            f"Statusnya {_ringkas_status(status)} karena total belanja hari ini "
            f"{logika.format_rupiah(total_hari_ini)} ({persen_teks} dari batas harian "
            f"{logika.format_rupiah(batas)}) melebihi 150% atau melewati dana bebas."
        )

    if no_pertanyaan == 2:
        if dana_habis:
            return (
                f"Belanja maksimal yang masih Sangat Aman adalah {logika.format_rupiah(0.0)} "
                f"karena dana bebas {logika.format_rupiah(dana_bebas)} sudah habis/tidak cukup "
                f"untuk tagihan tetap {logika.format_rupiah(tagihan)}."
            )
        if sudah_hari_ini > 0:
            return (
                f"Belanja tambahan maksimal yang masih Sangat Aman adalah "
                f"{logika.format_rupiah(maks_aman)} (batas 80% dari jatah harian "
                f"{logika.format_rupiah(batas)}, setelah dikurangi belanja hari ini "
                f"{logika.format_rupiah(sudah_hari_ini)})."
            )
        return (
            f"Belanja maksimal yang masih Sangat Aman adalah "
            f"{logika.format_rupiah(maks_aman)} (80% dari batas harian "
            f"{logika.format_rupiah(batas)} untuk {hari} hari)."
        )

    if no_pertanyaan == 3:
        if dana_habis:
            if hari_terakhir:
                return (
                    f"Dana bebas {logika.format_rupiah(dana_bebas)} dan sisa hari tinggal 1 "
                    f"(hari terakhir periode), sehingga tidak ada jatah harian tersisa "
                    f"dan saldo setelah belanja menjadi {logika.format_rupiah(simulasi['saldo_setelah'])}."
                )
            return (
                f"Dana bebas {logika.format_rupiah(dana_bebas)} sudah tidak mencukupi "
                f"untuk {hari} hari ke depan, sehingga jatah harian berikutnya tetap "
                f"{logika.format_rupiah(0.0)}."
            )
        if hari_terakhir:
            return (
                f"Sisa hari tinggal 1 (hari terakhir periode), jadi tidak ada hari berikutnya "
                f"setelah hari ini. Sisa saldo setelah belanja {logika.format_rupiah(nominal)} "
                f"adalah {logika.format_rupiah(simulasi['saldo_setelah'])}."
            )

        hari_berikutnya = simulasi["hari_berikutnya"]
        jatah_awal = simulasi["jatah_berikutnya_sebelum"]
        jatah_jadi = simulasi["jatah_berikutnya_sesudah"]
        selisih = simulasi["selisih_berikutnya"]

        teks_selisih = ""
        if selisih is not None and selisih < 0:
            teks_selisih = f" (turun {logika.format_rupiah(abs(selisih))}/hari)"
        elif selisih is not None and selisih > 0:
            teks_selisih = f" (naik {logika.format_rupiah(selisih)}/hari)"

        return (
            f"Untuk {hari_berikutnya} hari berikutnya, jatah harian berubah dari "
            f"{logika.format_rupiah(jatah_awal)} menjadi {logika.format_rupiah(jatah_jadi)}"
            f"{teks_selisih}."
        )

    if no_pertanyaan == 4:
        if dana_habis:
            if hari_terakhir:
                return (
                    f"Tunda belanja dan amankan saldo {logika.format_rupiah(saldo)} untuk "
                    f"tagihan tetap {logika.format_rupiah(tagihan)} karena dana bebas sudah "
                    f"habis dan ini hari terakhir."
                )
            return (
                f"Tunda belanja dan prioritaskan saldo {logika.format_rupiah(saldo)} untuk "
                f"tagihan tetap {logika.format_rupiah(tagihan)} karena dana bebas sudah habis."
            )
        if status == logika.STATUS_AMAN:
            if hari_terakhir:
                return (
                    f"Belanja {logika.format_rupiah(nominal)} aman dilakukan hari ini "
                    f"(hari terakhir) dengan sisa saldo {logika.format_rupiah(simulasi['saldo_setelah'])}."
                )
            return (
                f"Belanja {logika.format_rupiah(nominal)} masih aman dilakukan; jaga "
                f"pengeluaran tetap <= {logika.format_rupiah(maks_aman)} agar ritme aman terjaga."
            )
        if status == logika.STATUS_WASPADA:
            if hari_terakhir:
                return (
                    f"Jika jadi belanja {logika.format_rupiah(nominal)}, hentikan tambahan "
                    f"belanja hari ini karena sisa saldo akan menjadi "
                    f"{logika.format_rupiah(simulasi['saldo_setelah'])}."
                )
            return (
                f"Batasi belanja hingga {logika.format_rupiah(maks_aman)} bila ingin "
                f"kembali Sangat Aman, atau kurangi pengeluaran esok hari."
            )
        if status == logika.STATUS_PERINGATAN:
            if hari_terakhir:
                return (
                    f"Pertimbangkan menunda atau mengecilkan nominal dari "
                    f"{logika.format_rupiah(nominal)} karena hari ini hari terakhir dan "
                    f"saldo akan tersisa {logika.format_rupiah(simulasi['saldo_setelah'])}."
                )
            return (
                f"Turunkan nominal belanja ke {logika.format_rupiah(maks_aman)} atau tunda "
                f"agar jatah {simulasi['hari_berikutnya']} hari berikutnya tidak tertekan."
            )
        if hari_terakhir:
            return (
                f"Sebaiknya batalkan atau kurangi nominal {logika.format_rupiah(nominal)} "
                f"karena melampaui batas aman di hari terakhir periode."
            )
        return (
            f"Sebaiknya tunda atau turunkan nominal {logika.format_rupiah(nominal)} ke "
            f"maksimal {logika.format_rupiah(maks_aman)} agar dana bebas dan tagihan tetap aman."
        )

    return "Pilih salah satu pertanyaan yang tersedia."


SARAN_CEPAT = [
    "Kenapa statusnya begini?",
    "Berapa belanja maksimal?",
    "Apa dampaknya besok?",
    "Saya harus bagaimana?",
    "Tips hemat",
    "Cara menabung",
    "Arti status",
]


# (kata pemicu, balasan). Huruf berulang dipadatkan: "haiii" -> "hai", "okee" -> "oke".
OBROLAN_RINGAN = [
    (("makasih", "makasi", "mksh", "trims", "thanks", "thank you", "tengkyu", "terima kasih", "terimakasih"),
     "Sama-sama! 😊 Semoga belanjamu tetap aman. Kalau ada yang mau ditanyakan lagi, tulis saja."),
    (("apa kabar", "gimana kabar"),
     "Baik, terima kasih! 😊 Siap bantu cek belanjamu. Mau tanya apa?"),
    (("siapa kamu", "kamu siapa", "nama kamu", "kamu ai"),
     "Aku asisten tanya-jawab SmartBudget. Aku menjawab berdasarkan aturan, bukan AI."),
    (("bisa apa", "bantu apa", "help", "menu"),
     "Aku bisa jelaskan status, belanja maksimal, dampak ke hari berikutnya, saran, dan tips hemat."),
    (("pagi",), "Selamat pagi! ☀️ Ada rencana belanja hari ini?"),
    (("siang",), "Selamat siang! Ada yang mau dicek sebelum belanja?"),
    (("sore",), "Selamat sore! Mau cek sisa jatah belanja hari ini?"),
    (("malam",), "Selamat malam! 🌙 Sudah cek pengeluaran hari ini?"),
    (("hai", "hay", "halo", "helo", "hi", "hei", "p", "assalamualaikum"),
     "Hai! 👋 Ada yang bisa dibantu soal belanjamu?"),
    (("bye", "dadah", "sampai jumpa"), "Sampai jumpa! 👋 Jangan lupa cek dulu sebelum belanja."),
    (("oke", "okey", "okay", "ok", "sip", "siap", "baik", "iya", "ya", "mantap", "keren"),
     "Siap! 👍 Kalau masih ada yang mau ditanyakan, aku di sini."),
    (("maaf", "sory", "sorry"), "Tidak apa-apa 😊 Silakan lanjut bertanya."),
]


def _padatkan(teks):
    huruf = re.sub(r"[^a-z ]", " ", (teks or "").lower())
    huruf = re.sub(r"([a-z])\1+", r"\1", huruf)
    return f" {' '.join(huruf.split())} "


def balas_obrolan(teks):
    """Balasan untuk obrolan singkat; None jika tidak cocok. Dicocokkan per kata utuh."""
    t = _padatkan(teks)
    for pemicu, jawaban in OBROLAN_RINGAN:
        if any(_padatkan(k) in t for k in pemicu):
            return jawaban
    return None


# (kata pemicu, pilihan jawaban). Dijawab kapan saja, tanpa perlu cek kelayakan.
TOPIK_UMUM = [
    (("tips", "hemat", "irit", "boros"), [
        "Catat rencana belanja sebelum keluar rumah, lalu beli sesuai catatan.",
        "Tunda barang yang tidak mendesak selama 24 jam. Sering kali keinginannya hilang.",
        "Bawa botol minum dan bekal. Pengeluaran kecil harian cepat menumpuk.",
        "Pisahkan uang tagihan di awal bulan supaya tidak ikut terpakai.",
        "Tentukan satu hari tanpa jajan setiap minggu.",
    ]),
    (("nabung", "menabung", "tabungan"), [
        "Sisihkan tabungan begitu uang diterima, jangan menunggu sisa.",
        "Mulai dari nominal kecil tapi rutin, misalnya Rp 5.000 per hari.",
        "Simpan tabungan terpisah dari uang jajan supaya tidak tergoda.",
    ]),
    (("dana darurat", "darurat"), [
        "Dana darurat dipakai untuk hal mendesak, misalnya sakit atau perbaikan penting. Cicil sedikit demi sedikit.",
    ]),
    (("utang", "hutang", "paylater", "cicilan", "pinjol", "pinjam"), [
        "Hati-hati dengan paylater dan pinjaman: cek bunga, denda, dan apakah cicilannya sanggup dibayar.",
        "Kalau bisa ditunda dan ditabung dulu, itu lebih aman daripada berutang.",
    ]),
    (("diskon", "promo", "flash sale", "checkout"), [
        "Diskon baru hemat kalau barangnya memang kamu butuhkan.",
        "Sebelum checkout, tanya diri sendiri: kalau tidak diskon, aku tetap beli?",
    ]),
    (("kebutuhan", "keinginan"), [
        "Kebutuhan itu yang harus ada, seperti makan dan transport. Keinginan bisa ditunda.",
    ]),
    (("makan", "jajan", "kopi"), [
        "Masak atau bawa bekal beberapa kali seminggu bisa memangkas biaya makan.",
        "Jajan boleh, asal masih di dalam jatah harian. 😄",
    ]),
    (("uang saku", "gaji", "kiriman", "anak kos", "akhir bulan"), [
        "Begitu uang masuk: pisahkan tagihan, sisihkan tabungan, sisanya bagi per hari.",
    ]),
    (("arti status", "status apa", "warna"), [
        "Sangat Aman: sampai 80% jatah. Waspada: di atas 80% sampai 100%. "
        "Peringatan: di atas 100% sampai 150%. Bahaya: di atas 150% atau melebihi dana bebas.",
    ]),
    (("rumus", "cara hitung", "dihitung"), [
        "Dana bebas = saldo - tagihan. Batas harian = dana bebas / sisa hari. "
        "Persentase = (belanja hari ini + rencana belanja) / batas harian x 100.",
    ]),
    (("cara pakai", "cara menggunakan", "mulai dari mana"), [
        "Isi nama, saldo, sisa hari, dan nominal belanja, lalu tekan Cek Kelayakan.",
    ]),
    (("smartbudget", "aplikasi apa"), [
        "SmartBudget membantu menilai rencana belanja sebelum kamu membayar.",
    ]),
    (("preset",), ["Preset menyimpan saldo, tagihan, dan aturan hari supaya tidak perlu diketik ulang."]),
    (("riwayat", "histori"), ["Hasil pengecekanmu bisa dilihat lagi di halaman Riwayat."]),
    (("semangat", "capek", "pusing", "bokek"), [
        "Semangat! 💪 Mulai dari langkah kecil: cek dulu sebelum belanja.",
        "Tenang, keuangan bisa dirapikan pelan-pelan. Aku bantu hitung ya.",
    ]),
    (("lucu", "lelucon", "jokes"), [
        "Kenapa dompet tipis di akhir bulan? Karena sedang diet ketat. 😄",
        "Saldo dan aku punya kesamaan: sama-sama butuh diisi. 😅",
    ]),
]

# Dipakai kalau pengguna belum menekan Cek Kelayakan.
JAWABAN_TANPA_HASIL = {
    1: "Status ditentukan dari persentase belanja terhadap jatah harian.",
    2: "Batas Sangat Aman adalah 80% dari jatah harian, dikurangi belanja hari ini.",
    3: "Makin besar belanja hari ini, makin kecil jatah hari-hari berikutnya.",
    4: "Sisihkan tagihan dulu, lalu jaga belanja harian di bawah 80% jatah.",
}

JAWABAN_BINGUNG = [
    "Hmm, aku belum paham. Coba tanya soal tips hemat, nabung, paylater, atau arti status.",
    "Maaf, aku belum paham maksudnya. Bisa tanya cara hitung, batas belanja, atau dana darurat.",
    "Yang itu aku belum paham 😅 Coba: \"tips hemat\", \"cara pakai\", atau \"kasih jokes\".",
]


# Kata isian santai: hanya dipakai kalau tidak ada topik atau pertanyaan yang cocok.
ISIAN_SANTAI = [
    (("itu", "ini", "anu"), ["Yang mana nih? 😄 Tulis saja topiknya, misalnya hemat, nabung, atau status."]),
    (("oh", "o", "ooh", "gitu", "begitu"), ["Iya, begitu 😊 Ada lagi yang mau ditanyakan?"]),
    (("hm", "hmm", "em", "emm"), ["Lagi mikir ya? 🤔 Santai, tanya saja pelan-pelan."]),
    (("wkwk", "wk", "haha", "hehe", "hihi", "lol"), ["Hehe 😄 Mau lanjut cek belanja atau tanya tips?"]),
    (("yaudah", "udah", "sudah"), ["Oke, siap! Panggil aku lagi kalau butuh. 👋"]),
    (("ga", "gak", "nga", "ngak", "enggak", "engak", "tidak"), ["Oke, tidak apa-apa 😊"]),
    (("boleh", "mau", "bisa"), ["Boleh! Mau bahas apa: hemat, nabung, atau batas belanja?"]),
    (("anjay", "wah", "wow", "keren"), ["Hehe, makasih! 😆"]),
    (("lah", "loh", "dong", "deh", "sih"), ["Hehe, iya 😄 Coba jelaskan sedikit lagi maksudmu."]),
]


def balas_isian(teks):
    t = _padatkan(teks)
    if len(t.split()) > 2:  # kalimat panjang bukan sekadar isian
        return None
    for pemicu, pilihan in ISIAN_SANTAI:
        if any(_padatkan(k) in t or (k == "wkwk" and "wkw" in t) for k in pemicu):
            return random.choice(pilihan)
    return None


def balas(teks, hasil_terakhir=None):
    """Jawab teks bebas dengan mencocokkan kata kunci (bukan AI)."""
    t = (teks or "").lower()
    padat = _padatkan(t)

    def ada(*kata):
        return any(f" {_padatkan(k).strip()}" in padat for k in kata)

    bertanya = "?" in t or ada("kenapa", "mengapa", "berapa", "maksimal", "dampak",
                              "bagaimana", "gimana", "harus", "tips", "hemat")
    ringan = balas_obrolan(t)
    ada_topik = any(ada(*pemicu) for pemicu, _ in TOPIK_UMUM)
    ucapan = ada("makasih", "makasi", "terima kasih", "thanks", "maaf", "kabar", "kamu", "bisa apa")
    if ringan and (ucapan or not (bertanya or ada_topik)):
        return ringan
    for pemicu, pilihan in TOPIK_UMUM:
        if ada(*pemicu):
            return random.choice(pilihan)

    if ada("kenapa", "mengapa", "alasan"):
        nomor = 1
    elif ada("maksimal", "maks", "berapa", "batas"):
        nomor = 2
    elif ada("dampak", "besok", "berikutnya"):
        nomor = 3
    elif ada("saran", "harus", "bagaimana", "gimana", "sebaiknya"):
        nomor = 4
    else:
        return ringan or balas_isian(t) or random.choice(JAWABAN_BINGUNG)

    if hasil_terakhir is None:
        return (JAWABAN_TANPA_HASIL[nomor]
                + " Untuk angka milikmu, isi data lalu tekan Cek Kelayakan.")
    _, _, saldo, hari, nominal, _, tagihan, sudah = hasil_terakhir
    return jawab_pertanyaan(nomor, saldo, hari, nominal, tagihan, sudah)


if __name__ == "__main__":
    gagal = 0

    # 1. Status Sangat Aman (15 hari)
    j1 = jawab_pertanyaan(1, 1_500_000, 15, 40_000, 0, 0)
    j2 = jawab_pertanyaan(2, 1_500_000, 15, 40_000, 0, 0)
    j3 = jawab_pertanyaan(3, 1_500_000, 15, 40_000, 0, 0)
    j4 = jawab_pertanyaan(4, 1_500_000, 15, 40_000, 0, 0)

    uji = [
        ("P1 status aman", "Sangat Aman" in j1 and "Rp 40.000" in j1 and "40.00%" in j1),
        ("P2 maks aman 80.000", "Rp 80.000" in j2),
        ("P3 dampak 14 hari berikutnya", "14 hari berikutnya" in j3 and "Rp 104.286" in j3),
        ("P4 saran aman", "Rp 40.000" in j4 and "Rp 80.000" in j4),
        # 2. Dana bebas habis (saldo <= tagihan)
        (
            "Dana bebas habis P1-P4",
            "dana bebas" in jawab_pertanyaan(1, 500_000, 10, 50_000, 500_000, 0).lower()
            and "Rp 0" in jawab_pertanyaan(2, 500_000, 10, 50_000, 500_000, 0)
            and "Rp 0" in jawab_pertanyaan(3, 500_000, 10, 50_000, 500_000, 0)
            and "Tunda belanja" in jawab_pertanyaan(4, 500_000, 10, 50_000, 500_000, 0),
        ),
        # 3. Sisa hari tinggal 1
        (
            "Sisa hari 1 P3 & P4",
            "hari terakhir periode" in jawab_pertanyaan(3, 200_000, 1, 50_000, 0, 0)
            and "hari terakhir" in jawab_pertanyaan(4, 200_000, 1, 50_000, 0, 0),
        ),
        # 4. Dana bebas habis + sisa hari tinggal 1
        (
            "Dana bebas habis & hari 1",
            "hari terakhir periode" in jawab_pertanyaan(3, 300_000, 1, 50_000, 300_000, 0)
            and "hari terakhir" in jawab_pertanyaan(4, 300_000, 1, 50_000, 300_000, 0),
        ),
    ]

    for nama, ok in uji:
        print(f"[{'LOLOS' if ok else 'GAGAL'}] {nama}")
        gagal += not ok

    for masuk, harapan in [
        ("okey", "Siap!"), ("Okee", "Siap!"), ("makasi", "Sama-sama"), ("makasih atas sarannya", "Sama-sama"),
        ("haiii", "Hai!"), ("hallo", "Hai!"), ("apa kabar?", "Baik"), ("kamu siapa?", "bukan AI"),
        ("berapa maksimal", "Cek Kelayakan"), ("ok berapa maksimal", "Cek Kelayakan"),
        ("hari ini hujan", "belum paham"),
    ]:
        ok = harapan in balas(masuk)
        print(f"[{'LOLOS' if ok else 'GAGAL'}] Obrolan: {masuk}")
        gagal += not ok

    for masuk in ["tips hemat", "cara nabung gimana?", "paylater", "arti status", "kasih jokes dong"]:
        ok = "belum paham" not in balas(masuk) and "Cek Kelayakan." not in balas(masuk)
        print(f"[{'LOLOS' if ok else 'GAGAL'}] Topik: {masuk}")
        gagal += not ok

    for masuk in ["okeee", "maaf", "maaff yaa", "ituuuu\\", "ooh gitu", "hmmm", "wkwkwk", "yaudah", "gaaa"]:
        ok = "belum paham" not in balas(masuk)
        print(f"[{'LOLOS' if ok else 'GAGAL'}] Santai: {masuk}")
        gagal += not ok

    print("\nSEMUA UJI TANYA LOLOS" if gagal == 0 else f"\n{gagal} UJI TANYA GAGAL")
    raise SystemExit(1 if gagal else 0)