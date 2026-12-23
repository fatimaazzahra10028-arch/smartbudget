"""Layar pengisian nama pemilik (tampilan Flet saja)."""
import flet as ft

from app.tema import kartu_ios, logo_s


def layar_nama(p, isian, sudah_punya_nama, on_simpan, on_batal):
    """isian: ft.TextField yang dipakai ulang agar ketikan tidak hilang."""
    isian.color = p["teks"]
    isian.bgcolor = p["latar_input"]
    isian.on_submit = on_simpan
    tombol = [
        ft.Button("Simpan" if sudah_punya_nama else "Mulai", bgcolor=p["biru_ios"],
                  color="#FFFFFF", height=46, on_click=on_simpan)
    ]
    if sudah_punya_nama:
        tombol.append(ft.TextButton("Batal", on_click=on_batal))

    kartu = kartu_ios(
        p,
        ft.Column(
            tight=True,
            spacing=14,
            controls=[
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[logo_s(p, 64)]),
                ft.Text("Siapa namamu?", size=21, weight=ft.FontWeight.W_800,
                        color=p["teks"], text_align=ft.TextAlign.CENTER),
                ft.Text("Cukup diisi sekali. Nama disimpan di perangkat ini.", size=13,
                        color=p["teks_pudar"], text_align=ft.TextAlign.CENTER),
                isian,
                *tombol,
            ],
        ),
        padding=22,
    )
    return ft.SafeArea(
        expand=True,
        content=ft.Container(
            expand=True,
            bgcolor=p["latar"],
            alignment=ft.Alignment.CENTER,
            padding=18,
            content=ft.Container(width=380, content=kartu),
        ),
    )
