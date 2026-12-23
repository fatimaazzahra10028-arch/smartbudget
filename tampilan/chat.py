"""Pop-up obrolan melayang "Tanya SmartBudget" (tampilan Flet saja)."""
import asyncio

import flet as ft

from app import tanya


class ObrolanMelayang:
    def __init__(self, page, ambil_palet, ambil_konteks):
        """ambil_konteks() mengembalikan (nama, hasil_terakhir)."""
        self.page = page
        self.ambil_palet = ambil_palet
        self.ambil_konteks = ambil_konteks
        self.terbuka = False
        self.pesan = []  # daftar (dari_pengguna, teks)
        self.wadah = ft.Container(right=16)
        self._animasi_jalan = False
        self._robot = None
        self._cincin = None
        self._mata = []
        self._jendela_aktif = None
        self._sudah_tampil = False
        self._label_terlihat = True  # label hilang sendiri setelah beberapa detik

    def lapisan(self, lebar):
        """Dipanggil setiap halaman dirakit; hasilnya ditaruh di dalam ft.Stack."""
        self.lebar = lebar
        self.wadah.bottom = 24 if lebar >= 900 else 92  # di atas dock bawah
        self.wadah.content = self._isi()
        self._atur_skala()
        if not self._animasi_jalan:
            self._animasi_jalan = True
            self.page.run_task(self._animasikan)
        return self.wadah

    async def _animasikan(self):
        """Robot melayang naik-turun dan sesekali berkedip selama jendela tertutup."""
        langkah = 0
        gagal = 0
        while gagal < 5:  # berhenti jika halaman sudah ditutup
            await asyncio.sleep(0.9)
            if self.terbuka or self._robot is None:
                continue
            langkah += 1
            if langkah == 7 and self._label_terlihat:  # ± 6 detik: sisakan robot saja
                self._label_terlihat = False
                try:
                    self.wadah.content = self._isi()
                    self.page.update()
                except Exception:
                    pass
                continue
            try:
                self._robot.offset = ft.Offset(0, -0.14 if langkah % 2 else 0)
                self._robot.update()
                if self._cincin is not None:  # cincin membesar lalu memudar, bergantian
                    besar = langkah % 2 == 1
                    self._cincin.scale = 1.5 if besar else 1
                    self._cincin.opacity = 0 if besar else 0.55
                    self._cincin.update()
                if langkah % 4 == 0:
                    for tinggi in (2, 12):  # tutup lalu buka mata
                        for mata in self._mata:
                            mata.height = tinggi
                            mata.update()
                        await asyncio.sleep(0.18)
                gagal = 0
            except Exception:
                gagal += 1
        self._animasi_jalan = False  # bisa dimulai lagi saat halaman dirakit

    def _atur_skala(self):
        # di HP robot diperkecil agar tidak banyak menutupi isi halaman
        kecil = self.lebar < 900 and not self.terbuka
        self.wadah.scale = ft.Scale(0.75, alignment=ft.Alignment.BOTTOM_RIGHT) if kecil else 1

    def _segarkan(self):
        self.wadah.content = self._isi()
        self._atur_skala()
        self.page.update()

    def _buka(self, e):
        self.terbuka = True
        self._segarkan()
        # mulai kecil dan transparan, lalu membesar
        if self._jendela_aktif is not None:
            self._jendela_aktif.scale = 1
            self._jendela_aktif.opacity = 1
            self.page.update()

    def _tutup(self, e):
        self.terbuka = False
        self._sudah_tampil = False
        self._segarkan()

    def _kirim(self, teks):
        teks = (teks or "").strip()
        if not teks:
            return
        _, hasil = self.ambil_konteks()
        self.pesan.append((True, teks))
        self.pesan.append((False, tanya.balas(teks, hasil)))
        self._segarkan()

    def _isi(self):
        if not self.terbuka:
            return self._tombol()
        self._jendela_aktif = self._jendela()
        self._sudah_tampil = True
        return self._jendela_aktif

    def _tombol(self):
        p = self.ambil_palet()
        bayang = ft.BoxShadow(blur_radius=18, color="#33000000", offset=ft.Offset(0, 6))
        label = ft.Container(
            on_click=self._buka,
            bgcolor=p["permukaan"],
            border=ft.Border.all(0.8, p["garis"]),
            border_radius=14,
            padding=ft.Padding.symmetric(horizontal=12, vertical=8),
            shadow=bayang,
            content=ft.Row(
                tight=True,
                spacing=6,
                controls=[
                    ft.Icon(ft.Icons.CHAT_BUBBLE_ROUNDED, size=15, color=p["biru_ios"]),
                    ft.Text("Tanya SmartBudget", size=12, weight=ft.FontWeight.W_700, color=p["teks"]),
                ],
            ),
        )
        lencana = ft.Container(
            right=0,
            top=0,
            width=24,
            height=24,
            border_radius=10,
            bgcolor=p["permukaan"],
            border=ft.Border.all(1.5, p["biru_ios"]),
            alignment=ft.Alignment.CENTER,
            on_click=self._buka,
            content=ft.Icon(ft.Icons.CHAT_ROUNDED, size=13, color=p["biru_ios"]),
        )
        return ft.Column(
            tight=True,
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.END,
            controls=[
                *([label] if self._label_terlihat else []),
                ft.Stack(
                    width=72,
                    height=84,
                    controls=[
                        self._buat_cincin(p),
                        self._buat_robot(p, bayang),
                        lencana,
                        ft.Container(  # tanda tetap: ini tempat bertanya
                            bottom=0,
                            left=0,
                            right=0,
                            on_click=self._buka,
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.CENTER,
                                controls=[
                                    ft.Container(
                                        bgcolor=p["biru_ios"],
                                        border=ft.Border.all(2, p["permukaan"]),
                                        border_radius=12,
                                        padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                                        shadow=bayang,
                                        content=ft.Row(
                                            tight=True,
                                            spacing=3,
                                            controls=[
                                                ft.Icon(ft.Icons.AUTO_AWESOME_ROUNDED, size=11, color="#FFFFFF"),
                                                ft.Text("Tanya", size=10.5, weight=ft.FontWeight.W_800, color="#FFFFFF"),
                                            ],
                                        ),
                                    )
                                ],
                            ),
                        ),
                    ],
                ),
            ],
        )

    def _buat_cincin(self, p):
        self._cincin = ft.Container(
            left=0,
            top=0,
            width=66,
            height=66,
            border_radius=24,
            border=ft.Border.all(3, p["biru_ios"]),
            opacity=0.55,
            scale=1,
            animate_scale=ft.Animation(850, ft.AnimationCurve.EASE_OUT),
            animate_opacity=ft.Animation(850, ft.AnimationCurve.EASE_OUT),
        )
        return self._cincin

    def _buat_robot(self, p, bayang):
        self._mata = [
            ft.Container(
                width=6,
                height=12,
                border_radius=2,
                bgcolor="#7FE3FF",
                animate=ft.Animation(150, ft.AnimationCurve.EASE_IN_OUT),
            )
            for _ in range(2)
        ]
        wajah = ft.Column(
            tight=True,
            spacing=6,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Container(
                    width=44,
                    height=20,
                    border_radius=6,
                    bgcolor="#0B1F3A",
                    alignment=ft.Alignment.CENTER,
                    content=ft.Row(
                        tight=True,
                        spacing=16,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=self._mata,
                    ),
                ),
                ft.Container(width=14, height=4, border_radius=2, bgcolor="#0B1F3A"),
            ],
        )
        self._robot = ft.Container(
            on_click=self._buka,
            tooltip="Tanya SmartBudget",
            width=66,
            height=66,
            border_radius=24,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=["#32ADE6", p["biru_ios"]],  # sama dengan logo "S"
            ),
            alignment=ft.Alignment.CENTER,
            border=ft.Border.all(3, p["permukaan"]),
            shadow=bayang,
            offset=ft.Offset(0, 0),
            animate_offset=ft.Animation(900, ft.AnimationCurve.EASE_IN_OUT),
            content=wajah,
        )
        return self._robot

    def _gelembung(self, p, dari_pengguna, teks):
        lebar_gelembung = self._lebar_jendela() - 90
        return ft.Row(
            alignment=ft.MainAxisAlignment.END if dari_pengguna else ft.MainAxisAlignment.START,
            controls=[
                ft.Container(
                    width=lebar_gelembung,
                    bgcolor=p["biru_ios"] if dari_pengguna else p["latar_input"],
                    border_radius=16,
                    padding=12,
                    content=ft.Text(teks, size=13, color="#FFFFFF" if dari_pengguna else p["teks"]),
                )
            ],
        )

    def _lebar_jendela(self):
        return min(360, max(280, self.lebar - 32))

    def _jendela(self):
        p = self.ambil_palet()
        nama, _ = self.ambil_konteks()
        sapaan = f"Halo {nama}! " if nama.strip() else "Halo! "
        sapaan += "✨ Ada yang ingin ditanyakan soal belanja hari ini?"
        tinggi = min(520, max(360, (self.page.height or 700) - 190))

        saran = ft.Row(
            wrap=True,
            spacing=6,
            run_spacing=6,
            controls=[
                ft.Container(
                    on_click=lambda e, t=teks: self._kirim(t),
                    bgcolor=p["permukaan"],
                    border=ft.Border.all(0.8, p["garis"]),
                    border_radius=18,
                    padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                    ink=True,
                    content=ft.Text("💡 " + teks, size=12, weight=ft.FontWeight.W_600, color=p["teks_pudar"]),
                )
                for teks in tanya.SARAN_CEPAT
            ],
        )
        isian = ft.TextField(
            hint_text="Tanya SmartBudget...",
            expand=True,
            dense=True,
            filled=True,
            fill_color=p["latar_input"],
            text_style=ft.TextStyle(size=13, color=p["teks"]),
            on_submit=lambda e: self._kirim(e.control.value),
        )
        return ft.Container(
            width=self._lebar_jendela(),
            height=tinggi,
            scale=0.85 if not self._sudah_tampil else 1,
            opacity=0 if not self._sudah_tampil else 1,
            animate_scale=ft.Animation(260, ft.AnimationCurve.EASE_OUT_BACK),
            animate_opacity=ft.Animation(200),
            bgcolor=p["permukaan"],
            border_radius=24,
            padding=14,
            border=ft.Border.all(0.8, p["garis"]),
            shadow=ft.BoxShadow(blur_radius=30, color="#40000000", offset=ft.Offset(0, 10)),
            content=ft.Column(
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.SMART_TOY_OUTLINED, size=28, color=p["biru_ios"]),
                            ft.Text("Tanya SmartBudget", size=15, weight=ft.FontWeight.W_700, color=p["teks"], expand=True),
                            ft.IconButton(icon=ft.Icons.CLOSE_ROUNDED, tooltip="Tutup", on_click=self._tutup),
                        ]
                    ),
                    ft.Divider(height=1, color=p["garis"]),
                    ft.Column(
                        expand=True,
                        spacing=8,
                        scroll=ft.ScrollMode.AUTO,
                        auto_scroll=True,
                        controls=[
                            self._gelembung(p, False, sapaan),
                            saran,
                            *[self._gelembung(p, u, t) for u, t in self.pesan],
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            isian,
                            ft.IconButton(
                                icon=ft.Icons.SEND_ROUNDED,
                                icon_color="#FFFFFF",
                                bgcolor=p["biru_ios"],
                                on_click=lambda e: self._kirim(isian.value),
                            ),
                        ],
                    ),
                ],
            ),
        )