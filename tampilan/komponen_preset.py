"""Preset cepat dan perhitungan sisa hari untuk SmartBudget."""
import asyncio
import calendar
from datetime import datetime

import flet as ft

from app import logika
from app.tema import format_ribuan, header_grup_ios, kartu_ios

PRESET_BAWAAN = [
    {
        "id": "bawaan_mahasiswa",
        "nama": "Mahasiswa",
        "saldo": 1_200_000,
        "tagihan": 450_000,
        "mode_hari": "akhir_bulan",
        "hari_tetap": 15,
        "tanggal_gajian": None,
        "bawaan": True,
    },
    {
        "id": "bawaan_bulanan",
        "nama": "Pekerja Bulanan",
        "saldo": 4_500_000,
        "tagihan": 1_500_000,
        "mode_hari": "gajian",
        "hari_tetap": 25,
        "tanggal_gajian": 25,
        "bawaan": True,
    },
    {
        "id": "bawaan_mingguan",
        "nama": "Mingguan",
        "saldo": 350_000,
        "tagihan": 50_000,
        "mode_hari": "tetap",
        "hari_tetap": 7,
        "tanggal_gajian": None,
        "bawaan": True,
    },
]


def hitung_sisa_hari_akhir_bulan(acuan=None) -> int:
    sekarang = acuan or datetime.now()
    total_hari = calendar.monthrange(sekarang.year, sekarang.month)[1]
    return max(1, total_hari - sekarang.day + 1)


def hitung_sisa_hari_ke_tanggal(tanggal_target: int, acuan=None) -> int:
    sekarang = acuan or datetime.now()
    tgl = max(1, min(31, int(tanggal_target)))

    def buat_tanggal(tahun, bulan, hari_ke):
        maks_tgl = calendar.monthrange(tahun, bulan)[1]
        return datetime(tahun, bulan, min(hari_ke, maks_tgl)).date()

    hari_ini = sekarang.date()
    target_bulan_ini = buat_tanggal(sekarang.year, sekarang.month, tgl)
    if target_bulan_ini >= hari_ini:
        return max(1, (target_bulan_ini - hari_ini).days + 1)

    if sekarang.month == 12:
        tahun_depan, bulan_depan = sekarang.year + 1, 1
    else:
        tahun_depan, bulan_depan = sekarang.year, sekarang.month + 1
    target_bulan_depan = buat_tanggal(tahun_depan, bulan_depan, tgl)
    return max(1, (target_bulan_depan - hari_ini).days + 1)


def selesaikan_sisa_hari_preset(preset: dict) -> int:
    mode = preset.get("mode_hari", "akhir_bulan")
    if mode == "akhir_bulan":
        return hitung_sisa_hari_akhir_bulan()
    if mode == "gajian" and preset.get("tanggal_gajian"):
        return hitung_sisa_hari_ke_tanggal(preset["tanggal_gajian"])
    return max(1, int(preset.get("hari_tetap") or 7))


def buka_dialog_simpan_preset(
    page: ft.Page,
    palet: dict,
    daftar_preset: list,
    preset_aktif_id: str | None,
    nilai_awal: dict,
    on_simpan_preset,
):
    nama_awal = ""
    if preset_aktif_id:
        for pr in daftar_preset:
            if pr["id"] == preset_aktif_id and not pr.get("bawaan"):
                nama_awal = pr["nama"]
                break

    input_nama = ft.TextField(
        label="Nama preset",
        hint_text="contoh: Anak Kos Akhir Bulan",
        value=nama_awal,
        max_length=28,
        border_radius=12,
        filled=True,
        fill_color=palet["latar_input"],
        border_color=palet["garis"],
        focused_border_color=palet["biru_ios"],
        text_style=ft.TextStyle(size=14, color=palet["teks"]),
        label_style=ft.TextStyle(size=13, color=palet["teks_pudar"]),
    )
    input_saldo = ft.TextField(
        label="Saldo awal / sisa saldo (Rp)",
        value=nilai_awal.get("saldo", ""),
        keyboard_type=ft.KeyboardType.NUMBER,
        border_radius=12,
        filled=True,
        fill_color=palet["latar_input"],
        border_color=palet["garis"],
        focused_border_color=palet["biru_ios"],
        text_style=ft.TextStyle(size=14, color=palet["teks"]),
        label_style=ft.TextStyle(size=13, color=palet["teks_pudar"]),
    )
    input_tagihan = ft.TextField(
        label="Tagihan tetap (Rp, opsional)",
        value=nilai_awal.get("tagihan", ""),
        keyboard_type=ft.KeyboardType.NUMBER,
        border_radius=12,
        filled=True,
        fill_color=palet["latar_input"],
        border_color=palet["garis"],
        focused_border_color=palet["biru_ios"],
        text_style=ft.TextStyle(size=14, color=palet["teks"]),
        label_style=ft.TextStyle(size=13, color=palet["teks_pudar"]),
    )
    dd_mode_hari = ft.Dropdown(
        label="Aturan jumlah hari",
        value="akhir_bulan",
        border_radius=12,
        filled=True,
        fill_color=palet["latar_input"],
        border_color=palet["garis"],
        focused_border_color=palet["biru_ios"],
        text_style=ft.TextStyle(size=14, color=palet["teks"]),
        options=[
            ft.DropdownOption(key="akhir_bulan", text="Otomatis sampai akhir bulan"),
            ft.DropdownOption(key="gajian", text="Sampai tanggal gajian"),
            ft.DropdownOption(key="tetap", text="Gunakan jumlah hari tetap"),
        ],
    )
    input_hari_atau_tgl = ft.TextField(
        label="Sisa hari",
        value=nilai_awal.get("hari") or str(hitung_sisa_hari_akhir_bulan()),
        keyboard_type=ft.KeyboardType.NUMBER,
        border_radius=12,
        filled=True,
        fill_color=palet["latar_input"],
        border_color=palet["garis"],
        focused_border_color=palet["biru_ios"],
        text_style=ft.TextStyle(size=14, color=palet["teks"]),
        label_style=ft.TextStyle(size=13, color=palet["teks_pudar"]),
    )
    teks_galat = ft.Text("", size=12.5, color=palet["gaya"][logika.STATUS_BAHAYA][1])

    def saat_ubah_mode(ev):
        # tanggal gajian dan jumlah hari berbeda arti, jadi isiannya tidak boleh terbawa
        if dd_mode_hari.value == "gajian":
            input_hari_atau_tgl.label = "Tanggal gajian (1–31)"
            input_hari_atau_tgl.value = ""
        else:
            input_hari_atau_tgl.label = "Sisa hari"
            input_hari_atau_tgl.value = nilai_awal.get("hari") or str(hitung_sisa_hari_akhir_bulan())
        input_hari_atau_tgl.update()

    dd_mode_hari.on_select = saat_ubah_mode

    def format_field(ev):
        ev.control.value = format_ribuan(ev.control.value)
        ev.control.update()

    input_saldo.on_change = format_field
    input_tagihan.on_change = format_field

    async def konfirmasi(ev):
        nama_p = (input_nama.value or "").strip()
        if not nama_p:
            teks_galat.value = "Nama preset wajib diisi."
            teks_galat.update()
            return

        ok, galat, nilai = logika.validasi_input(
            "Preset",
            input_saldo.value,
            input_hari_atau_tgl.value,
            "1",
            input_tagihan.value,
            "",
        )
        if not ok:
            teks_galat.value = (
                galat.get("saldo")
                or galat.get("hari")
                or galat.get("tagihan")
                or "Periksa kembali isian preset."
            )
            teks_galat.update()
            return

        mode_h = dd_mode_hari.value or "akhir_bulan"
        tgl_gajian = None
        if mode_h == "gajian":
            if nilai["hari"] < 1 or nilai["hari"] > 31:
                teks_galat.value = "Tanggal gajian harus antara 1 sampai 31."
                teks_galat.update()
                return
            tgl_gajian = nilai["hari"]

        preset_baru = {
            "id": f"kustom_{int(datetime.now().timestamp() * 1000)}",
            "nama": nama_p,
            "saldo": nilai["saldo"],
            "tagihan": nilai["tagihan"],
            "mode_hari": mode_h,
            "hari_tetap": nilai["hari"],
            "tanggal_gajian": tgl_gajian,
            "bawaan": False,
        }
        page.pop_dialog()
        await on_simpan_preset(preset_baru)

    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            bgcolor=palet["permukaan"],
            shape=ft.RoundedRectangleBorder(radius=16),
            title=ft.Text("Simpan preset kondisi", weight=ft.FontWeight.W_700, color=palet["teks"]),
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    input_nama,
                    input_saldo,
                    input_tagihan,
                    dd_mode_hari,
                    input_hari_atau_tgl,
                    teks_galat,
                ],
            ),
            actions=[
                ft.TextButton("Batal", on_click=lambda ev: page.pop_dialog()),
                ft.TextButton(
                    "Simpan & pakai",
                    on_click=lambda ev: asyncio.create_task(konfirmasi(ev)),
                    style=ft.ButtonStyle(color=palet["biru_ios"]),
                ),
            ],
        )
    )


def kartu_profil_preset(
    palet: dict,
    daftar_preset: list,
    preset_aktif_id: str | None,
    pesan_status: str,
    on_pilih_preset,
    on_hapus_preset,
    on_buka_dialog,
) -> ft.Container:
    baris_preset = []
    for pr in daftar_preset:
        aktif = preset_aktif_id == pr["id"]
        sisa_h = selesaikan_sisa_hari_preset(pr)
        if pr.get("mode_hari") == "gajian" and pr.get("tanggal_gajian"):
            label_waktu = f"{sisa_h} hr (gajian tgl {pr['tanggal_gajian']})"
        elif pr.get("mode_hari") == "akhir_bulan":
            label_waktu = f"{sisa_h} hr (akhir bln)"
        else:
            label_waktu = f"{sisa_h} hr"

        detail = (
            f"{logika.format_rupiah(pr['saldo'])}  •  "
            f"Tagihan {logika.format_rupiah(pr.get('tagihan') or 0)}  •  {label_waktu}"
        )

        baris_preset.append(
            ft.Container(
                on_click=lambda e, item=pr: on_pilih_preset(item),
                bgcolor=palet["biru_muda_ios"] if aktif else palet["latar_input"],
                border_radius=12,
                padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                border=ft.Border.all(
                    1.2 if aktif else 0.8,
                    palet["biru_ios"] if aktif else palet["garis"],
                ),
                ink=True,
                content=ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                    controls=[
                        ft.Icon(
                            ft.Icons.RADIO_BUTTON_CHECKED_ROUNDED
                            if aktif
                            else ft.Icons.BOOKMARK_OUTLINE_ROUNDED,
                            size=18,
                            color=palet["biru_ios"] if aktif else palet["teks_pudar"],
                        ),
                        ft.Column(
                            expand=True,
                            spacing=2,
                            controls=[
                                ft.Text(
                                    pr["nama"],
                                    size=14,
                                    weight=ft.FontWeight.W_700,
                                    color=palet["biru_ios"] if aktif else palet["teks"],
                                ),
                                ft.Text(detail, size=12, color=palet["teks_pudar"]),
                            ],
                        ),
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                            icon_color=palet["gaya"][logika.STATUS_BAHAYA][1],
                            tooltip="Hapus preset",
                            visible=not pr.get("bawaan", False),
                            on_click=lambda e, pid=pr["id"]: asyncio.create_task(
                                on_hapus_preset(pid)
                            ),
                        ),
                    ],
                ),
            )
        )

    isi = [
        ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                header_grup_ios(palet, "Profil / Preset Cepat", ft.Icons.BOLT_ROUNDED),
                ft.TextButton(
                    content=ft.Row(
                        tight=True,
                        spacing=4,
                        controls=[
                            ft.Icon(ft.Icons.ADD_ROUNDED, size=16, color=palet["biru_ios"]),
                            ft.Text(
                                "Simpan preset",
                                size=12.5,
                                weight=ft.FontWeight.W_600,
                                color=palet["biru_ios"],
                            ),
                        ],
                    ),
                    on_click=on_buka_dialog,
                    style=ft.ButtonStyle(
                        bgcolor=palet["biru_muda_ios"],
                        shape=ft.RoundedRectangleBorder(radius=10),
                        padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                    ),
                ),
            ],
        ),
        ft.Text(
            "Pilih profil untuk mengisi saldo, tagihan, dan sisa hari otomatis tanpa mengetik ulang.",
            size=12.5,
            color=palet["teks_pudar"],
        ),
        *baris_preset,
    ]

    if pesan_status:
        isi.append(
            ft.Text(
                pesan_status,
                size=12.5,
                weight=ft.FontWeight.W_600,
                color=palet["biru_ios"],
            )
        )

    return kartu_ios(palet, ft.Column(spacing=10, controls=isi))