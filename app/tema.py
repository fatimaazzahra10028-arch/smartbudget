"""Palet warna iOS dan komponen visual dasar SmartBudget."""
import re

import flet as ft

from app import logika

KUNCI_RIWAYAT = "smartbudget_riwayat"
KUNCI_TEMA = "smartbudget_mode_gelap"
KUNCI_PRESET = "smartbudget_preset_kustom"

KATEGORI = [
    "Makan & minum",
    "Transportasi",
    "Belanja",
    "Hiburan",
    "Kebutuhan rumah",
    "Lainnya",
]
NOMINAL_CEPAT = [10_000, 25_000, 50_000, 100_000, 200_000]

TEMA_TERANG = {
    "biru_ios": "#007AFF",
    "biru_muda_ios": "#E5F1FF",
    "latar": "#F2F2F7",
    "latar_input": "#F7F7FA",
    "teks": "#000000",
    "teks_pudar": "#8E8E93",
    "garis": "#E5E5EA",
    "permukaan": "#FFFFFF",
    "bayangan": "#0A000000",
    "logo_bayangan": "#24007AFF",
    "gaya": {
        logika.STATUS_AMAN: ("aman", "#248A3D", "#EAF9EE", ft.Icons.CHECK_CIRCLE_ROUNDED),
        logika.STATUS_WASPADA: ("waspada", "#B25000", "#FFF6E5", ft.Icons.ERROR_OUTLINE_ROUNDED),
        logika.STATUS_PERINGATAN: ("peringatan", "#C93400", "#FFF0EB", ft.Icons.WARNING_AMBER_ROUNDED),
        logika.STATUS_BAHAYA: ("bahaya", "#D70015", "#FFECEE", ft.Icons.DANGEROUS_ROUNDED),
    },
}

TEMA_GELAP = {
    "biru_ios": "#0A84FF",
    "biru_muda_ios": "#1A324D",
    "latar": "#000000",
    "latar_input": "#2C2C2E",
    "teks": "#FFFFFF",
    "teks_pudar": "#98989F",
    "garis": "#38383A",
    "permukaan": "#1C1C1E",
    "bayangan": "#40000000",
    "logo_bayangan": "#330A84FF",
    "gaya": {
        logika.STATUS_AMAN: ("aman", "#30D158", "#132A1B", ft.Icons.CHECK_CIRCLE_ROUNDED),
        logika.STATUS_WASPADA: ("waspada", "#FF9F0A", "#2E2109", ft.Icons.ERROR_OUTLINE_ROUNDED),
        logika.STATUS_PERINGATAN: ("peringatan", "#FF6432", "#2E150C", ft.Icons.WARNING_AMBER_ROUNDED),
        logika.STATUS_BAHAYA: ("bahaya", "#FF453A", "#2F1212", ft.Icons.DANGEROUS_ROUNDED),
    },
}


def ambil_palet(mode_gelap: bool) -> dict:
    return TEMA_GELAP if mode_gelap else TEMA_TERANG


def format_ribuan(teks: str) -> str:
    digit = re.sub(r"\D", "", teks or "")
    return f"{int(digit):,}".replace(",", ".") if digit else ""


def logo_s(palet: dict, ukuran: int = 40) -> ft.Container:
    return ft.Container(
        width=ukuran,
        height=ukuran,
        border_radius=ukuran * 0.24,
        alignment=ft.Alignment.CENTER,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=["#32ADE6", palet["biru_ios"]],
        ),
        shadow=ft.BoxShadow(
            blur_radius=10,
            color=palet["logo_bayangan"],
            offset=ft.Offset(0, 3),
        ),
        content=ft.Text(
            "S",
            size=ukuran * 0.56,
            weight=ft.FontWeight.W_800,
            color="#FFFFFF",
        ),
    )


def kartu_ios(palet: dict, isi, padding: int = 16, key=None) -> ft.Container:
    if isinstance(isi, ft.Column) and isi.horizontal_alignment in (
        None,
        ft.CrossAxisAlignment.START,
    ):
        isi.horizontal_alignment = ft.CrossAxisAlignment.STRETCH

    return ft.Container(
        key=key,
        content=isi,
        bgcolor=palet["permukaan"],
        border_radius=16,
        padding=padding,
        border=ft.Border.all(0.8, palet["garis"]),
        shadow=ft.BoxShadow(
            blur_radius=12,
            spread_radius=-2,
            color=palet["bayangan"],
            offset=ft.Offset(0, 3),
        ),
    )


def header_grup_ios(palet: dict, teks: str, ikon, warna=None) -> ft.Row:
    return ft.Row(
        spacing=8,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Icon(ikon, size=18, color=warna or palet["biru_ios"]),
            ft.Text(
                teks.upper(),
                size=12,
                weight=ft.FontWeight.W_600,
                color=palet["teks_pudar"],
            ),
        ],
    )


def gauge_berzona(palet: dict, persen: float, warna_aktif: str) -> ft.Column:
    """Meteran horizontal terbagi 4 zona (0-80%, 80-100%, 100-150%, >150%) + penanda posisi."""
    w_aman = palet["gaya"][logika.STATUS_AMAN][1]
    w_waspada = palet["gaya"][logika.STATUS_WASPADA][1]
    w_peringatan = palet["gaya"][logika.STATUS_PERINGATAN][1]
    w_bahaya = palet["gaya"][logika.STATUS_BAHAYA][1]

    # Skala visual 0..180% agar zona >150% tetap terlihat proporsional
    skala_maks = 180.0
    if persen is None or persen != persen or persen in (float("inf"), float("-inf")):
        rasio = 1.0
    else:
        rasio = max(0.0, min(1.0, float(persen) / skala_maks))

    posisi_kiri = max(1, int(round(rasio * 1000)))
    posisi_kanan = max(1, 1000 - posisi_kiri)

    bar_zona = ft.Row(
        spacing=2,
        controls=[
            ft.Container(
                expand=80,
                height=12,
                bgcolor=w_aman,
                border_radius=ft.BorderRadius.only(top_left=6, bottom_left=6),
            ),
            ft.Container(
                expand=20,
                height=12,
                bgcolor=w_waspada,
            ),
            ft.Container(
                expand=50,
                height=12,
                bgcolor=w_peringatan,
            ),
            ft.Container(
                expand=30,
                height=12,
                bgcolor=w_bahaya,
                border_radius=ft.BorderRadius.only(top_right=6, bottom_right=6),
            ),
        ],
    )

    baris_penanda = ft.Row(
        spacing=0,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Container(expand=posisi_kiri),
            ft.Container(
                width=14,
                height=14,
                border_radius=7,
                bgcolor=warna_aktif,
                border=ft.Border.all(2.2, palet["permukaan"]),
                shadow=ft.BoxShadow(
                    blur_radius=6,
                    color=palet["bayangan"],
                    offset=ft.Offset(0, 2),
                ),
            ),
            ft.Container(expand=posisi_kanan),
        ],
    )

    label_zona = ft.Row(
        spacing=2,
        controls=[
            ft.Container(
                expand=80,
                content=ft.Text("0–80%", size=11, color=palet["teks_pudar"], max_lines=1, no_wrap=True),
            ),
            ft.Container(
                expand=20,
                content=ft.Text("100%", size=11, text_align=ft.TextAlign.CENTER, color=palet["teks_pudar"], max_lines=1, no_wrap=True),
            ),
            ft.Container(
                expand=50,
                content=ft.Text("150%", size=11, text_align=ft.TextAlign.CENTER, color=palet["teks_pudar"], max_lines=1, no_wrap=True),
            ),
            ft.Container(
                expand=30,
                content=ft.Text(">150%", size=11, text_align=ft.TextAlign.RIGHT, color=palet["teks_pudar"], max_lines=1, no_wrap=True),
            ),
        ],
    )

    return ft.Column(
        spacing=4,
        controls=[
            baris_penanda,
            bar_zona,
            label_zona,
        ],
    )