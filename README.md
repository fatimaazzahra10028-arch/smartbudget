# SmartBudget

**SmartBudget: Sistem Cek Kelayakan Belanja dan Status Keuangan Harian**
UTS/UAS Pemrograman Dasar - Fatima Azzahra, NIM 73010260113, Prodi Teknologi Informasi, UIN Salatiga.

Aplikasi pembuat keputusan *sebelum* transaksi (bukan pencatat pengeluaran): pengguna memasukkan sisa saldo,
sisa hari, tagihan tetap, belanja yang sudah dilakukan hari ini, dan nominal belanja, lalu aplikasi menilai
apakah belanja itu **Sangat Aman**, **Waspada**, **Peringatan**, atau **Bahaya**.

## Struktur proyek

```
smartbudget/
  main.py                    PINTU MASUK: merakit halaman dan menghubungkan semuanya
  pyproject.toml             konfigurasi proyek dan build (flet)
  README.md                  dokumen ini

  app/                       LOGIKA (tanpa tampilan)
    logika.py                rumus, status, validasi   (uji: python -m app.logika)
    tanya.py                 jawaban "Tanya SmartBudget" berbasis aturan   (uji: python -m app.tanya)
    tema.py                  warna terang/gelap dan komponen dasar (kartu, meteran, logo)
    konfigurasi.py           ISI SENDIRI: alamat website (URL_WEB) dan unduhan APK (URL_APK)

  tampilan/                  TAMPILAN (Flet)
    beranda.py               halaman Beranda
    profil.py                layar "Siapa namamu?" (diisi sekali)
    chat.py                  pop-up robot melayang "Tanya SmartBudget"
    komponen_preset.py       preset cepat dan hitung sisa hari

  assets/                    gambar (dibuat oleh tools/buat_ikon.py)
    icon.png                 ikon aplikasi
    icon_android.png         ikon Android
    splash.png               layar pembuka
    icon_adaptive_*.png      cadangan ikon adaptif

  tools/
    buat_ikon.py             pembuat gambar di assets/ (opsional, hasilnya sudah disertakan)
```

Aturan sederhana: **semua yang menghitung ada di `app/`, semua yang tampil di layar ada di `tampilan/`.**

## Alur halaman

`Beranda` -> `Cek Kelayakan` -> `Riwayat` -> `Info`, ditambah robot **Tanya SmartBudget** yang melayang di semua halaman.
Nama diisi sekali di awal (disimpan di perangkat) dan dapat diubah lewat ikon pensil di Beranda atau avatar di sidebar.

## Menjalankan

```bash
python -m venv venv
venv\Scripts\activate            # Mac/Linux: source venv/bin/activate
pip install "flet>=1.1.4,<1.3" pillow
python -m app.logika             # uji logika, semua harus LOLOS
python -m app.tanya              # uji tanya-jawab, semua harus LOLOS
flet run                         # desktop;  atau: flet run --web  (browser)
```

## Membuat ikon (opsional)

```bash
python tools/buat_ikon.py        # jalankan dari folder utama proyek
```

## Build

```bash
flet build apk                   # Android: hasil di build/apk/
flet build web                   # website statis (bisa dipasang sebagai PWA): hasil di build/web/
```

Jika build APK gagal karena SDK, jalankan `flutter doctor` dan `flutter doctor --android-licenses`, lalu ulangi.

## Memasang APK di Android

1. Salin file `.apk` ke HP.
2. Buka dari aplikasi **File**, izinkan **Instal dari sumber tidak dikenal** jika diminta.
3. Ketuk **Instal**, lalu buka **SmartBudget**.

## Rumus

```
dana_bebas         = sisa_saldo - tagihan_tetap
batas_harian       = dana_bebas / sisa_hari
persentase_belanja = ((belanja_hari_ini + nominal_belanja) / batas_harian) * 100
maksimal_aman      = 0,8 * batas_harian - belanja_hari_ini      (tidak kurang dari 0)
```

## Aturan status

| Kondisi | Status |
|---|---|
| persentase <= 80% | SANGAT AMAN |
| persentase > 80% dan <= 100% | WASPADA / PAS-PASAN |
| persentase > 100% dan <= 150% | PERINGATAN / MELEBIHI BATAS |
| persentase > 150%, atau nominal > dana_bebas, atau dana_bebas <= 0 | BAHAYA / TRANSAKSI SANGAT TIDAK DISARANKAN |

## Perubahan dari rancangan UTS

- Tagihan tetap bulanan dan belanja hari ini ikut dihitung (menjawab batasan di bab 3.1 dokumen UTS).
- Belanja maksimal yang masih Sangat Aman, simulasi dampak ke hari berikutnya, dan meteran 4 zona.
- Beranda, preset cepat, riwayat (cari, ubah, hapus, ringkasan kategori), mode gelap, tampilan responsif.
- Nama pengguna diisi sekali sebagai profil.
- "Tanya SmartBudget": asisten tanya-jawab berbasis aturan (`if/elif`), bukan AI, bekerja tanpa internet.

Batasan: tagihan tetap dan belanja hari ini diisi manual (aplikasi tidak membaca saldo rekening), dan
tagihan dianggap belum dibayar sampai akhir bulan.
