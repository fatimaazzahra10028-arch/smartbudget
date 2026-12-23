"""Halaman Beranda SmartBudget (tampilan Flet saja)."""
from datetime import datetime

import flet as ft

from app import logika
from app.tema import gauge_berzona, header_grup_ios, kartu_ios

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]

IKON_KATEGORI = {
    "Makan & minum": ft.Icons.RESTAURANT_ROUNDED,
    "Transportasi": ft.Icons.DIRECTIONS_BUS_ROUNDED,
    "Belanja": ft.Icons.SHOPPING_BAG_ROUNDED,
    "Hiburan": ft.Icons.SPORTS_ESPORTS_ROUNDED,
    "Kebutuhan rumah": ft.Icons.HOME_REPAIR_SERVICE_ROUNDED,
}

TIPS = [
    "Cek dulu sebelum membayar. Satu menit mengecek bisa menyelamatkan jatah seharian.",
    "Pisahkan uang tagihan di awal bulan supaya tidak ikut terpakai untuk jajan.",
    "Belanja di bawah 80% jatah harian membuat status tetap Sangat Aman.",
    "Tunda barang yang tidak mendesak 24 jam. Sering kali keinginannya hilang sendiri.",
    "Isi belanja hari ini kalau sudah jajan, supaya hitungan jatahnya lebih jujur.",
    "Bawa bekal beberapa kali seminggu, pengeluaran kecil harian cepat menumpuk.",
    "Kalau status Peringatan, kurangi belanja besok supaya sisa bulan tetap aman.",
]


def _sapaan():
    jam = datetime.now().hour
    if jam < 11:
        return "Selamat pagi"
    if jam < 15:
        return "Selamat siang"
    if jam < 18:
        return "Selamat sore"
    return "Selamat malam"


def _tanggal():
    n = datetime.now()
    return f"{HARI[n.weekday()]}, {n.day} {BULAN[n.month - 1]} {n.year}"


def halaman_beranda(p, nama, riwayat, saldo_terlihat, on_mata, on_buka, on_tanya,
                    on_ubah_nama, lebar=390):
    """on_buka(indeks): 0 = Cek, 1 = Riwayat, 2 = Info."""
    lebar_layar = lebar >= 900
    terakhir = riwayat[0] if riwayat else None
    nama = (nama or (terakhir or {}).get("nama") or "").strip()
    putih = "#FFFFFF"
    sembunyi = "Rp ••••"

    def uang(nilai):
        return logika.format_rupiah(nilai) if saldo_terlihat else sembunyi

    # ------------------------------------------------------------- kartu utama
    if terakhir:
        jatah = float(terakhir.get("batas_harian") or 0)
        judul_besar = uang(jatah)
        keterangan = "Jatah belanja harian (dari cek terakhir)"
    else:
        judul_besar = "Belum ada data"
        keterangan = "Cek belanja pertamamu untuk melihat jatah harian"

    def mini(label, nilai):
        return ft.Container(
            expand=True,
            bgcolor="#26FFFFFF",
            border_radius=14,
            padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            content=ft.Column(
                spacing=2,
                controls=[
                    ft.Text(label, size=11, color="#DDEEFF"),
                    ft.Text(nilai, size=13.5, weight=ft.FontWeight.W_700, color=putih, no_wrap=True),
                ],
            ),
        )

    if terakhir:
        baris_mini = ft.Row(
            spacing=8,
            controls=[
                mini("Saldo", uang(float(terakhir.get("saldo") or 0))),
                mini("Tagihan tetap", uang(float(terakhir.get("tagihan") or 0))),
                mini("Sisa hari", f"{int(terakhir.get('hari') or 0)} hari"),
            ],
        )
    else:
        baris_mini = ft.Container()

    hero = ft.Container(
        border_radius=24,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=["#32ADE6", "#0057D9"],
        ),
        content=ft.Stack(
            controls=[
                ft.Container(right=-40, top=-50, width=170, height=170, border_radius=85, bgcolor="#1AFFFFFF"),
                ft.Container(right=60, bottom=-70, width=120, height=120, border_radius=60, bgcolor="#14FFFFFF"),
                ft.Container(
                    padding=20,
                    content=ft.Column(
                        spacing=10,
                        controls=[
                            ft.Row(
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Column(
                                        spacing=0,
                                        expand=True,
                                        controls=[
                                            ft.Text(_tanggal(), size=11.5, color="#DDEEFF"),
                                            ft.Text(
                                                f"{_sapaan()}, {nama} 👋" if nama else f"{_sapaan()} 👋",
                                                size=16,
                                                weight=ft.FontWeight.W_700,
                                                color=putih,
                                            ),
                                        ],
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.EDIT_ROUNDED,
                                        icon_size=16,
                                        icon_color=putih,
                                        tooltip="Ubah nama",
                                        on_click=on_ubah_nama,
                                    ),
                                ],
                            ),
                            ft.Row(
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Column(
                                        spacing=2,
                                        expand=True,
                                        controls=[
                                            ft.Text(keterangan, size=12, color="#DDEEFF"),
                                            ft.Text(judul_besar, size=28, weight=ft.FontWeight.W_800, color=putih),
                                        ],
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.VISIBILITY_ROUNDED if saldo_terlihat else ft.Icons.VISIBILITY_OFF_ROUNDED,
                                        icon_color=putih,
                                        tooltip="Tampilkan / sembunyikan angka",
                                        on_click=on_mata,
                                    ),
                                ],
                            ),
                            baris_mini,
                            ft.Button(
                                "Cek belanja sekarang",
                                icon=ft.Icons.ARROW_FORWARD_ROUNDED,
                                bgcolor=putih,
                                color="#0057D9",
                                height=46,
                                on_click=lambda e: on_buka(0),
                            ),
                        ],
                    ),
                ),
            ]
        ),
    )

    # ------------------------------------------------------------ kondisi terakhir
    if terakhir and terakhir.get("status") in p["gaya"]:
        _, warna, latar, ikon = p["gaya"][terakhir["status"]]
        persen = terakhir.get("persen")
        teks_persen = logika.format_persen(persen) if persen is not None else "-"
        kondisi = kartu_ios(
            p,
            ft.Column(
                spacing=10,
                controls=[
                    header_grup_ios(p, "Kondisi terakhir", ft.Icons.MONITOR_HEART_ROUNDED),
                    ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Container(
                                width=44,
                                height=44,
                                border_radius=14,
                                bgcolor=latar,
                                alignment=ft.Alignment.CENTER,
                                content=ft.Icon(ikon, size=24, color=warna),
                            ),
                            ft.Column(
                                spacing=1,
                                expand=True,
                                controls=[
                                    ft.Text(terakhir["status"], size=13.5, weight=ft.FontWeight.W_800, color=warna),
                                    ft.Text(f"Belanja {uang(float(terakhir.get('nominal') or 0))} • {teks_persen} dari jatah",
                                            size=12, color=p["teks_pudar"]),
                                ],
                            ),
                        ],
                    ),
                    gauge_berzona(p, persen, warna),
                    ft.Text(str(terakhir.get("pesan") or ""), size=12.5, color=p["teks"]),
                ],
            ),
        )
    else:
        kondisi = kartu_ios(
            p,
            ft.Column(
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=56,
                        height=56,
                        border_radius=18,
                        bgcolor=p["biru_muda_ios"],
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(ft.Icons.SHIELD_ROUNDED, size=28, color=p["biru_ios"]),
                    ),
                    ft.Text("Belum ada pengecekan", size=14, weight=ft.FontWeight.W_700, color=p["teks"]),
                    ft.Text(
                        "SmartBudget menilai belanja SEBELUM kamu membayar: Sangat Aman, Waspada, Peringatan, atau Bahaya.",
                        size=12.5,
                        color=p["teks_pudar"],
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
            padding=20,
        )

    # -------------------------------------------------------------------- menu
    def menu(label, ikon, aksi):
        return ft.Container(
            expand=True,
            on_click=aksi,
            ink=True,
            border_radius=14,
            padding=6,
            content=ft.Column(
                spacing=6,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=52,
                        height=52,
                        border_radius=18,
                        bgcolor=p["biru_muda_ios"],
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(ikon, size=26, color=p["biru_ios"]),
                    ),
                    ft.Text(label, size=11.5, color=p["teks"], text_align=ft.TextAlign.CENTER),
                ],
            ),
        )

    baris_menu = kartu_ios(
        p,
        ft.Row(
            controls=[
                menu("Cek Belanja", ft.Icons.FACT_CHECK_ROUNDED, lambda e: on_buka(0)),
                menu("Riwayat", ft.Icons.HISTORY_ROUNDED, lambda e: on_buka(1)),
                menu("Tanya", ft.Icons.SMART_TOY_ROUNDED, on_tanya),
                menu("Info", ft.Icons.INFO_ROUNDED, lambda e: on_buka(2)),
            ]
        ),
        padding=10,
    )

    # -------------------------------------------------------------------- tips
    tips = kartu_ios(
        p,
        ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.START,
            spacing=12,
            controls=[
                ft.Container(
                    width=40,
                    height=40,
                    border_radius=13,
                    bgcolor="#FFF6E5" if p["latar"] != "#000000" else "#2E2109",
                    alignment=ft.Alignment.CENTER,
                    content=ft.Icon(ft.Icons.LIGHTBULB_ROUNDED, size=22, color="#FF9F0A"),
                ),
                ft.Column(
                    spacing=2,
                    expand=True,
                    controls=[
                        ft.Text("Tips hari ini", size=13.5, weight=ft.FontWeight.W_700, color=p["teks"]),
                        ft.Text(TIPS[datetime.now().toordinal() % len(TIPS)], size=12.5, color=p["teks_pudar"]),
                    ],
                ),
            ],
        ),
    )

    # --------------------------------------------------------------- aktivitas
    isi_aktivitas = [
        ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                header_grup_ios(p, "Aktivitas terakhir", ft.Icons.RECEIPT_LONG_ROUNDED),
                ft.TextButton("Lihat semua", on_click=lambda e: on_buka(1)) if riwayat else ft.Container(),
            ],
        )
    ]
    for item in riwayat[:4]:
        kat = str(item.get("kategori") or "Belanja")
        warna = p["gaya"].get(item.get("status"), (None, p["biru_ios"]))[1]
        isi_aktivitas.append(
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.Container(
                        width=38,
                        height=38,
                        border_radius=12,
                        bgcolor=p["biru_muda_ios"],
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(IKON_KATEGORI.get(kat, ft.Icons.RECEIPT_LONG_ROUNDED), size=19, color=p["biru_ios"]),
                    ),
                    ft.Column(
                        spacing=0,
                        expand=True,
                        controls=[
                            ft.Text(kat, size=13, weight=ft.FontWeight.W_600, color=p["teks"]),
                            ft.Text(str(item.get("waktu") or ""), size=11, color=p["teks_pudar"]),
                        ],
                    ),
                    ft.Text(uang(float(item.get("nominal") or 0)), size=13, weight=ft.FontWeight.W_700, color=p["teks"]),
                    ft.Container(width=9, height=9, border_radius=5, bgcolor=warna, tooltip=str(item.get("status") or "")),
                ],
            )
        )
    if not riwayat:
        isi_aktivitas.append(ft.Text("Belum ada pengecekan.", size=13, color=p["teks_pudar"]))
    aktivitas = kartu_ios(p, ft.Column(spacing=12, controls=isi_aktivitas))

    # ----------------------------------------------------------------- susunan
    if lebar_layar:
        return ft.Column(
            spacing=14,
            controls=[
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    spacing=14,
                    controls=[
                        ft.Column(expand=True, spacing=14, controls=[hero, kondisi]),
                        ft.Column(expand=True, spacing=14, controls=[baris_menu, tips, aktivitas]),
                    ],
                ),
                ft.Container(height=20),
            ],
        )
    return ft.Column(
        spacing=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[hero, baris_menu, kondisi, tips, aktivitas, ft.Container(height=90)],
    )
