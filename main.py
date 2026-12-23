"""SmartBudget - entry point tampilan responsif bergaya iOS."""
import asyncio
import json
import math
from datetime import datetime

import flet as ft

from app import konfigurasi, logika
from tampilan.beranda import halaman_beranda
from tampilan.profil import layar_nama
from tampilan.chat import ObrolanMelayang
from tampilan.komponen_preset import (
    PRESET_BAWAAN,
    buka_dialog_simpan_preset,
    hitung_sisa_hari_akhir_bulan,
    kartu_profil_preset,
    selesaikan_sisa_hari_preset,
)
from app.tema import (
    KATEGORI,
    KUNCI_PRESET,
    KUNCI_RIWAYAT,
    KUNCI_TEMA,
    NOMINAL_CEPAT,
    ambil_palet,
    format_ribuan,
    gauge_berzona,
    header_grup_ios,
    kartu_ios,
    logo_s,
)


def buat_border_input(warna_normal, warna_fokus, radius=12, lebar_normal=1.0, lebar_fokus=1.8):
    normal = ft.OutlineInputBorder(
        border_radius=ft.BorderRadius.all(radius),
        side=ft.BorderSide(color=warna_normal, width=lebar_normal),
    )
    fokus = ft.OutlineInputBorder(
        border_radius=ft.BorderRadius.all(radius),
        side=ft.BorderSide(color=warna_fokus, width=lebar_fokus),
    )
    return {
        ft.ControlState.DEFAULT: normal,
        ft.ControlState.FOCUSED: fokus,
    }


async def main(page: ft.Page):
    page.title = "SmartBudget"
    page.padding = 0

    prefs = ft.SharedPreferences()
    page.services.append(prefs)
    peluncur = ft.UrlLauncher()
    page.services.append(peluncur)

    riwayat = []
    preset_kustom = []
    mode_gelap = False
    indeks_aktif = 3  # 3 = Beranda, halaman pertama
    saldo_terlihat = True
    nama_profil = ""
    sedang_ubah_nama = False
    isian_nama = ft.TextField(label="Nama", max_length=30, capitalization=ft.TextCapitalization.WORDS)
    hasil_terakhir = None
    preset_aktif_id = None
    pesan_status_preset = ""
    kolom_scroll_aktif = None
    sidebar_terbuka = False  # False = rail ikon ramping, True = sidebar penuh
    kata_kunci_riwayat = ""

    # Referensi kontrol aktif pada halaman Cek Kelayakan agar bisa di-update tanpa reset scroll & fokus
    ref_ringkasan_jatah = {"container": None, "teks": None}
    ref_field_nominal = {"control": None}
    ref_area_hasil = {"container": None}

    state_form = {
        "nama": "",
        "saldo": "",
        "tagihan": "",
        "hari": "",
        "kategori": KATEGORI[0],
        "hari_ini": "",
        "nominal": "",
        "catatan": "",
    }
    galat_form = {}

    try:
        mentah = await prefs.get(KUNCI_RIWAYAT)
        riwayat = json.loads(mentah) if mentah else []
    except Exception:
        riwayat = []

    try:
        mentah_preset = await prefs.get(KUNCI_PRESET)
        preset_kustom = json.loads(mentah_preset) if mentah_preset else []
        if not isinstance(preset_kustom, list):
            preset_kustom = []
    except Exception:
        preset_kustom = []

    try:
        simpanan_tema = await prefs.get(KUNCI_TEMA)
        try:
            nama_profil = str(json.loads(await prefs.get("smartbudget_nama") or '""'))
        except Exception:
            nama_profil = ""
        if simpanan_tema is not None:
            mode_gelap = bool(json.loads(simpanan_tema))
    except Exception:
        mode_gelap = False

    def palet():
        return ambil_palet(mode_gelap)

    obrolan = ObrolanMelayang(
        page, palet, lambda: (state_form["nama"], hasil_terakhir)
    )

    def semua_preset():
        return list(PRESET_BAWAAN) + list(preset_kustom)

    def terapkan_tema():
        p = palet()
        page.bgcolor = p["latar"]
        page.theme_mode = ft.ThemeMode.DARK if mode_gelap else ft.ThemeMode.LIGHT
        page.theme = ft.Theme(color_scheme_seed=p["biru_ios"], use_material3=True)

    terapkan_tema()

    async def simpan_json(kunci, data):
        try:
            await prefs.set(kunci, json.dumps(data, ensure_ascii=False))
        except Exception:
            pass

    if not page.web:
        p_splash = palet()
        page.add(
            ft.SafeArea(
                expand=True,
                content=ft.Container(
                    expand=True,
                    alignment=ft.Alignment.CENTER,
                    bgcolor=p_splash["latar"],
                    content=ft.Column(
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=10,
                        controls=[
                            logo_s(p_splash, 92),
                            ft.Container(height=6),
                            ft.Text("SmartBudget", size=28, weight=ft.FontWeight.W_700, color=p_splash["teks"]),
                            ft.Text("Cek dulu, baru belanja", size=15, color=p_splash["teks_pudar"]),
                        ],
                    ),
                ),
            )
        )
        await asyncio.sleep(1.5)
        page.controls.clear()

    def hitung_teks_ringkasan_jatah():
        _, _, nilai = logika.validasi_input(
            "x",
            state_form["saldo"],
            state_form["hari"],
            "1",
            state_form["tagihan"],
            state_form["hari_ini"],
        )
        if not {"saldo", "hari", "tagihan"}.issubset(nilai.keys()):
            return None

        dana, batas = logika.hitung_jatah(nilai["saldo"], nilai["hari"], nilai["tagihan"])
        if dana <= 0:
            return "Saldo belum cukup untuk menutup tagihan tetap."

        sudah = nilai.get("hari_ini", 0.0)
        maks = logika.nominal_maks_aman(nilai["saldo"], nilai["hari"], nilai["tagihan"], sudah)
        teks = f"Jatah/hari {logika.format_rupiah(batas)}  •  Maks aman {logika.format_rupiah(maks)}"
        if sudah > 0:
            teks += f"  •  Sisa hari ini {logika.format_rupiah(max(0.0, batas - sudah))}"
        return teks

    def buat_ringkasan_jatah():
        p = palet()
        teks = hitung_teks_ringkasan_jatah()
        teks_ctrl = ft.Text(
            teks or "",
            size=13,
            weight=ft.FontWeight.W_600,
            color=p["biru_ios"],
            expand=True,
        )
        kontainer = ft.Container(
            visible=teks is not None,
            bgcolor=p["biru_muda_ios"],
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=14, vertical=10),
            animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            content=ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.SAVINGS_OUTLINED, color=p["biru_ios"], size=20),
                    teks_ctrl,
                ],
            ),
        )
        ref_ringkasan_jatah["container"] = kontainer
        ref_ringkasan_jatah["teks"] = teks_ctrl
        return kontainer

    def segarkan_ringkasan_jatah_saja():
        kontainer = ref_ringkasan_jatah["container"]
        teks_ctrl = ref_ringkasan_jatah["teks"]
        if kontainer is None or teks_ctrl is None:
            return
        teks = hitung_teks_ringkasan_jatah()
        if teks is None:
            if kontainer.visible:
                kontainer.visible = False
                kontainer.update()
        else:
            teks_ctrl.value = teks
            kontainer.visible = True
            kontainer.update()

    def set_nilai_nominal_tanpa_reset_scroll(nominal_terformat):
        state_form["nominal"] = nominal_terformat
        galat_form.pop("nominal", None)
        ctrl = ref_field_nominal["control"]
        if ctrl is not None and ctrl.page is not None:
            ctrl.value = nominal_terformat
            ctrl.error = None
            ctrl.update()
        else:
            rakit_halaman(page.width or 390)
            page.update()

    def saat_ubah_teks(kunci, format_angka=False):
        def handler(e):
            val = e.control.value or ""
            if format_angka:
                baru = format_ribuan(val)
                if baru != val:
                    e.control.value = baru
                    e.control.update()
                val = baru
            state_form[kunci] = val
            if kunci in galat_form:
                del galat_form[kunci]
                e.control.error = None
                e.control.update()
            if kunci in ("saldo", "hari", "tagihan", "hari_ini"):
                segarkan_ringkasan_jatah_saja()

        return handler

    def saat_ubah_kategori(e):
        state_form["kategori"] = e.control.value or KATEGORI[0]

    def pilih_preset(preset):
        nonlocal preset_aktif_id, pesan_status_preset
        sisa_hari = selesaikan_sisa_hari_preset(preset)
        tagihan_val = float(preset.get("tagihan") or 0)
        state_form["saldo"] = format_ribuan(str(int(preset.get("saldo") or 0)))
        state_form["tagihan"] = format_ribuan(str(int(tagihan_val))) if tagihan_val > 0 else ""
        state_form["hari"] = str(sisa_hari)
        for k in ("saldo", "tagihan", "hari"):
            galat_form.pop(k, None)

        preset_aktif_id = preset["id"]
        if preset.get("mode_hari") == "gajian" and preset.get("tanggal_gajian"):
            ket_hari = f"{sisa_hari} hr (tgl {preset['tanggal_gajian']})"
        elif preset.get("mode_hari") == "akhir_bulan":
            ket_hari = f"{sisa_hari} hr (akhir bln)"
        else:
            ket_hari = f"{sisa_hari} hr"

        pesan_status_preset = f"Preset '{preset['nama']}' aktif ({logika.format_rupiah(preset['saldo'])} • {ket_hari})."
        rakit_halaman(page.width or 390)
        page.update()

    async def simpan_preset_baru(preset_baru):
        nonlocal preset_kustom, preset_aktif_id, pesan_status_preset
        preset_kustom = [pr for pr in preset_kustom if pr["nama"].lower() != preset_baru["nama"].lower()]
        preset_kustom.append(preset_baru)
        preset_aktif_id = preset_baru["id"]
        await simpan_json(KUNCI_PRESET, preset_kustom)

        sisa_h = selesaikan_sisa_hari_preset(preset_baru)
        state_form["saldo"] = format_ribuan(str(int(preset_baru["saldo"])))
        state_form["tagihan"] = (
            format_ribuan(str(int(preset_baru["tagihan"]))) if preset_baru["tagihan"] > 0 else ""
        )
        state_form["hari"] = str(sisa_h)
        pesan_status_preset = f"Preset '{preset_baru['nama']}' disimpan dan aktif."
        rakit_halaman(page.width or 390)
        page.update()

    async def hapus_preset(preset_id):
        nonlocal preset_kustom, preset_aktif_id, pesan_status_preset
        preset_kustom = [pr for pr in preset_kustom if pr.get("id") != preset_id]
        if preset_aktif_id == preset_id:
            preset_aktif_id = None
        await simpan_json(KUNCI_PRESET, preset_kustom)
        pesan_status_preset = "Preset kustom dihapus."
        rakit_halaman(page.width or 390)
        page.update()

    def isi_otomatis_hari(e):
        state_form["hari"] = str(hitung_sisa_hari_akhir_bulan())
        galat_form.pop("hari", None)
        rakit_halaman(page.width or 390)
        page.update()

    def pilih_nominal_cepat(nominal):
        def handler(e):
            set_nilai_nominal_tanpa_reset_scroll(format_ribuan(str(nominal)))

        return handler

    def pakai_nominal_maks_aman(maks_val):
        bulat = max(1, int(round(float(maks_val))))
        set_nilai_nominal_tanpa_reset_scroll(format_ribuan(str(bulat)))

    def pakai_ulang_riwayat(item):
        nonlocal indeks_aktif, hasil_terakhir, preset_aktif_id
        kat_item = item.get("kategori") or KATEGORI[0]
        state_form["nama"] = str(item.get("nama") or "")
        state_form["kategori"] = kat_item if kat_item in KATEGORI else KATEGORI[-1]
        state_form["saldo"] = (
            format_ribuan(str(int(round(float(item["saldo"])))))
            if isinstance(item.get("saldo"), (int, float)) and float(item["saldo"]) > 0
            else ""
        )
        state_form["tagihan"] = (
            format_ribuan(str(int(round(float(item["tagihan"])))))
            if isinstance(item.get("tagihan"), (int, float)) and float(item["tagihan"]) > 0
            else ""
        )
        state_form["hari"] = (
            str(int(round(float(item["hari"]))))
            if isinstance(item.get("hari"), (int, float)) and float(item["hari"]) > 0
            else ""
        )
        state_form["hari_ini"] = (
            format_ribuan(str(int(round(float(item["hari_ini"])))))
            if isinstance(item.get("hari_ini"), (int, float)) and float(item["hari_ini"]) > 0
            else ""
        )
        state_form["nominal"] = (
            format_ribuan(str(int(round(float(item["nominal"])))))
            if isinstance(item.get("nominal"), (int, float)) and float(item["nominal"]) > 0
            else ""
        )
        state_form["catatan"] = str(item.get("catatan") or "")[:40]
        galat_form.clear()
        hasil_terakhir = None
        preset_aktif_id = None
        indeks_aktif = 0
        rakit_halaman(page.width or 390)
        page.update()

    def buka_dialog_edit_riwayat(item):
        p = palet()
        border_edit = buat_border_input(p["garis"], p["biru_ios"])
        kat_awal = item.get("kategori") or KATEGORI[0]
        if kat_awal not in KATEGORI:
            kat_awal = KATEGORI[-1]

        input_nominal = ft.TextField(
            label="Nominal belanja (Rp)",
            value=(
                format_ribuan(str(int(round(float(item["nominal"])))))
                if isinstance(item.get("nominal"), (int, float)) and float(item["nominal"]) > 0
                else ""
            ),
            keyboard_type=ft.KeyboardType.NUMBER,
            filled=True,
            fill_color=p["latar_input"],
            border=border_edit,
            text_style=ft.TextStyle(size=14, weight=ft.FontWeight.W_600, color=p["teks"]),
            label_style=ft.TextStyle(size=13, color=p["teks_pudar"]),
        )
        dd_kat_edit = ft.Dropdown(
            label="Kategori",
            value=kat_awal,
            filled=True,
            fill_color=p["latar_input"],
            border=border_edit,
            text_style=ft.TextStyle(size=14, color=p["teks"]),
            options=[ft.DropdownOption(key=k, text=k) for k in KATEGORI],
        )
        input_catatan = ft.TextField(
            label="Catatan",
            hint_text="Opsional (maks. 40 karakter)",
            value=str(item.get("catatan") or ""),
            max_length=40,
            filled=True,
            fill_color=p["latar_input"],
            border=border_edit,
            text_style=ft.TextStyle(size=14, color=p["teks"]),
            label_style=ft.TextStyle(size=13, color=p["teks_pudar"]),
        )

        punya_data_hitung = (
            isinstance(item.get("saldo"), (int, float))
            and float(item.get("saldo") or 0) > 0
            and isinstance(item.get("hari"), (int, float))
            and float(item.get("hari") or 0) > 0
        )

        input_saldo_edit = ft.TextField(
            label="Sisa saldo (Rp)",
            value=(
                format_ribuan(str(int(round(float(item["saldo"])))))
                if isinstance(item.get("saldo"), (int, float)) and float(item["saldo"]) > 0
                else ""
            ),
            keyboard_type=ft.KeyboardType.NUMBER,
            visible=punya_data_hitung,
            filled=True,
            fill_color=p["latar_input"],
            border=border_edit,
            text_style=ft.TextStyle(size=14, color=p["teks"]),
            label_style=ft.TextStyle(size=13, color=p["teks_pudar"]),
        )
        input_tagihan_edit = ft.TextField(
            label="Tagihan tetap (Rp, opsional)",
            value=(
                format_ribuan(str(int(round(float(item["tagihan"])))))
                if isinstance(item.get("tagihan"), (int, float)) and float(item["tagihan"]) > 0
                else ""
            ),
            keyboard_type=ft.KeyboardType.NUMBER,
            visible=punya_data_hitung,
            filled=True,
            fill_color=p["latar_input"],
            border=border_edit,
            text_style=ft.TextStyle(size=14, color=p["teks"]),
            label_style=ft.TextStyle(size=13, color=p["teks_pudar"]),
        )
        input_hari_edit = ft.TextField(
            label="Sisa hari",
            value=(
                str(int(round(float(item["hari"]))))
                if isinstance(item.get("hari"), (int, float)) and float(item["hari"]) > 0
                else ""
            ),
            keyboard_type=ft.KeyboardType.NUMBER,
            visible=punya_data_hitung,
            filled=True,
            fill_color=p["latar_input"],
            border=border_edit,
            text_style=ft.TextStyle(size=14, color=p["teks"]),
            label_style=ft.TextStyle(size=13, color=p["teks_pudar"]),
        )
        input_hari_ini_edit = ft.TextField(
            label="Sudah belanja hari ini (Rp, opsional)",
            value=(
                format_ribuan(str(int(round(float(item["hari_ini"])))))
                if isinstance(item.get("hari_ini"), (int, float)) and float(item["hari_ini"]) > 0
                else ""
            ),
            keyboard_type=ft.KeyboardType.NUMBER,
            visible=punya_data_hitung,
            filled=True,
            fill_color=p["latar_input"],
            border=border_edit,
            text_style=ft.TextStyle(size=14, color=p["teks"]),
            label_style=ft.TextStyle(size=13, color=p["teks_pudar"]),
        )

        teks_galat = ft.Text("", size=12.5, color=p["gaya"][logika.STATUS_BAHAYA][1])

        def format_field(ev):
            ev.control.value = format_ribuan(ev.control.value)
            ev.control.update()

        input_nominal.on_change = format_field
        input_saldo_edit.on_change = format_field
        input_tagihan_edit.on_change = format_field
        input_hari_ini_edit.on_change = format_field

        async def simpan_edit(ev):
            catatan_baru = (input_catatan.value or "").strip()[:40]
            kategori_baru = dd_kat_edit.value or kat_awal

            if punya_data_hitung:
                ok, galat, nilai = logika.validasi_input(
                    item.get("nama") or "Pengguna",
                    input_saldo_edit.value,
                    input_hari_edit.value,
                    input_nominal.value,
                    input_tagihan_edit.value,
                    input_hari_ini_edit.value,
                )
                if not ok:
                    teks_galat.value = (
                        galat.get("nominal")
                        or galat.get("saldo")
                        or galat.get("hari")
                        or galat.get("tagihan")
                        or galat.get("hari_ini")
                        or "Periksa kembali nilai isian."
                    )
                    teks_galat.update()
                    return

                batas, persen, status, pesan = logika.cek_kelayakan(
                    nilai["saldo"],
                    nilai["hari"],
                    nilai["nominal"],
                    nilai["tagihan"],
                    nilai["hari_ini"],
                )
                for r in riwayat:
                    if r.get("id") == item.get("id"):
                        r["saldo"] = nilai["saldo"]
                        r["hari"] = nilai["hari"]
                        r["nominal"] = nilai["nominal"]
                        r["tagihan"] = nilai["tagihan"]
                        r["hari_ini"] = nilai["hari_ini"]
                        r["kategori"] = kategori_baru
                        r["catatan"] = catatan_baru
                        r["batas_harian"] = batas
                        r["persen"] = persen if math.isfinite(persen) else None
                        r["status"] = status
                        r["pesan"] = pesan
                        break
            else:
                try:
                    nom_baru = logika.ubah_ke_angka(input_nominal.value)
                except (ValueError, TypeError):
                    teks_galat.value = "Nominal belanja harus berupa angka lebih dari 0."
                    teks_galat.update()
                    return
                if nom_baru != nom_baru or nom_baru <= 0:
                    teks_galat.value = "Nominal belanja harus lebih besar dari 0."
                    teks_galat.update()
                    return

                for r in riwayat:
                    if r.get("id") == item.get("id"):
                        r["nominal"] = nom_baru
                        r["kategori"] = kategori_baru
                        r["catatan"] = catatan_baru
                        break

            await simpan_json(KUNCI_RIWAYAT, riwayat)
            page.pop_dialog()
            rakit_halaman(page.width or 390)
            page.update()

        konten_edit = [
            input_nominal,
            dd_kat_edit,
            input_catatan,
        ]
        if punya_data_hitung:
            konten_edit.extend([
                input_saldo_edit,
                input_tagihan_edit,
                input_hari_edit,
                input_hari_ini_edit,
            ])
        else:
            konten_edit.append(
                ft.Text(
                    "Riwayat lama: status & persentase tidak dihitung ulang otomatis.",
                    size=12,
                    color=p["teks_pudar"],
                )
            )
        konten_edit.append(teks_galat)

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=p["permukaan"],
                shape=ft.RoundedRectangleBorder(radius=16),
                title=ft.Text("Edit riwayat", weight=ft.FontWeight.W_700, color=p["teks"]),
                content=ft.Container(
                    width=460,
                    content=ft.Column(
                        scroll=ft.ScrollMode.AUTO,
                        tight=True,
                        spacing=10,
                        controls=konten_edit,
                    ),
                ),
                actions=[
                    ft.TextButton("Batal", on_click=lambda ev: page.pop_dialog()),
                    ft.TextButton(
                        "Simpan",
                        on_click=lambda ev: asyncio.create_task(simpan_edit(ev)),
                        style=ft.ButtonStyle(color=p["biru_ios"]),
                    ),
                ],
            )
        )

    async def gulir_ke_hasil():
        lebar_sekarang = page.width or 390
        if lebar_sekarang >= 900 or kolom_scroll_aktif is None:
            return
        await asyncio.sleep(0.22)
        try:
            await kolom_scroll_aktif.scroll_to(
                key="bagian_hasil",
                duration=450,
                curve=ft.AnimationCurve.EASE_OUT_CUBIC,
            )
        except Exception:
            try:
                await kolom_scroll_aktif.scroll_to(
                    offset=-1,
                    duration=450,
                    curve=ft.AnimationCurve.EASE_OUT_CUBIC,
                )
            except Exception:
                pass

    async def cek_kelayakan(e):
        nonlocal hasil_terakhir
        ok, galat, nilai = logika.validasi_input(
            state_form["nama"],
            state_form["saldo"],
            state_form["hari"],
            state_form["nominal"],
            state_form["tagihan"],
            state_form["hari_ini"],
        )
        galat_form.clear()
        galat_form.update(galat)

        if not ok:
            hasil_terakhir = None
            rakit_halaman(page.width or 390)
            page.update()
            return

        hasil = logika.cek_kelayakan(
            nilai["saldo"],
            nilai["hari"],
            nilai["nominal"],
            nilai["tagihan"],
            nilai["hari_ini"],
        )
        kategori = state_form["kategori"] or KATEGORI[-1]
        hasil_terakhir = (
            nilai["nama"],
            kategori,
            nilai["saldo"],
            nilai["hari"],
            nilai["nominal"],
            hasil,
            nilai["tagihan"],
            nilai["hari_ini"],
        )

        batas, persen, status, pesan = hasil
        item_baru = {
            "id": datetime.now().timestamp(),
            "waktu": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "nama": nilai["nama"],
            "kategori": kategori,
            "catatan": state_form["catatan"].strip()[:40],
            "saldo": nilai["saldo"],
            "tagihan": nilai["tagihan"],
            "hari": nilai["hari"],
            "hari_ini": nilai["hari_ini"],
            "nominal": nilai["nominal"],
            "batas_harian": batas,
            "persen": persen if math.isfinite(persen) else None,
            "status": status,
            "pesan": pesan,
        }
        riwayat.insert(0, item_baru)
        await simpan_json(KUNCI_RIWAYAT, riwayat)
        rakit_halaman(page.width or 390)
        page.update()
        await gulir_ke_hasil()

    def kosongkan_isian(e):
        nonlocal hasil_terakhir, preset_aktif_id, pesan_status_preset
        for k in state_form:
            state_form[k] = KATEGORI[0] if k == "kategori" else ""
        galat_form.clear()
        hasil_terakhir = None
        preset_aktif_id = None
        pesan_status_preset = ""
        rakit_halaman(page.width or 390)
        page.update()

    def buat_field(label, kunci, *, hint="", ikon=None, angka=False, expand=False, max_len=None, kapital=None, ref_simpan=None):
        p = palet()
        tf = ft.TextField(
            label=label,
            hint_text=hint or None,
            value=state_form[kunci],
            error=galat_form.get(kunci),
            max_length=max_len,
            capitalization=kapital,
            prefix_icon=ikon,
            keyboard_type=ft.KeyboardType.NUMBER if angka else ft.KeyboardType.TEXT,
            expand=expand,
            on_change=saat_ubah_teks(kunci, format_angka=angka),
            filled=True,
            fill_color=p["latar_input"],
            border=buat_border_input(p["garis"], p["biru_ios"]),
            text_style=ft.TextStyle(size=14.5, weight=ft.FontWeight.W_600 if angka else ft.FontWeight.W_500, color=p["teks"]),
            label_style=ft.TextStyle(size=13, color=p["teks_pudar"]),
            content_padding=ft.Padding.symmetric(horizontal=14, vertical=14),
        )
        if ref_simpan is not None:
            ref_simpan["control"] = tf
        return tf

    def susun_blok_hasil(nama, kategori, saldo, hari, nominal, tagihan, sudah_hari_ini, hasil_override=None, pesan_override=None, tampilkan_rekomendasi=False):
        p = palet()
        if hasil_override is not None:
            batas, persen, status, pesan = hasil_override
        elif isinstance(saldo, (int, float)) and isinstance(hari, (int, float)) and isinstance(nominal, (int, float)) and hari > 0:
            batas, persen, status, pesan = logika.cek_kelayakan(
                float(saldo),
                int(hari),
                float(nominal),
                float(tagihan or 0),
                float(sudah_hari_ini or 0),
            )
        else:
            batas = 0.0
            persen = None
            status = logika.STATUS_AMAN
            pesan = pesan_override or ""

        if pesan_override:
            pesan = pesan_override

        _, warna, latar, ikon = p["gaya"][status]

        def baris_singkat(label, nilai, tebal=False, warna_nilai=None):
            return ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(expand=5, content=ft.Text(label, size=13, color=p["teks_pudar"])),
                    ft.Container(
                        expand=6,
                        alignment=ft.Alignment.CENTER_RIGHT,
                        content=ft.Text(
                            nilai,
                            size=13.5,
                            text_align=ft.TextAlign.RIGHT,
                            weight=ft.FontWeight.W_700 if tebal else ft.FontWeight.W_600,
                            color=warna_nilai or p["teks"],
                        ),
                    ),
                ],
            )

        rincian_items = [
            header_grup_ios(p, "Angka utama", ft.Icons.RECEIPT_LONG_ROUNDED),
            baris_singkat("Batas harian", logika.format_rupiah(batas)),
            ft.Divider(height=1, color=p["garis"]),
            baris_singkat("Nominal belanja", logika.format_rupiah(nominal), tebal=True, warna_nilai=warna),
        ]

        simulasi_items = [header_grup_ios(p, "Dampak sisa hari", ft.Icons.TIMELINE_ROUNDED)]
        rekomendasi_controls = []

        if isinstance(saldo, (int, float)) and isinstance(hari, (int, float)) and hari > 0:
            dana_bebas = float(saldo) - float(tagihan or 0)
            saldo_setelah = float(saldo) - float(nominal)
            maks_aman = logika.nominal_maks_aman(float(saldo), int(hari), float(tagihan or 0), float(sudah_hari_ini or 0))
            simulasi = logika.simulasi_dampak_belanja(
                float(saldo), int(hari), float(nominal), float(tagihan or 0), float(sudah_hari_ini or 0)
            )

            rincian_items.extend([
                ft.Divider(height=1, color=p["garis"]),
                baris_singkat("Saldo setelah", logika.format_rupiah(saldo_setelah)),
            ])
            if dana_bebas > 0:
                rincian_items.extend([
                    ft.Divider(height=1, color=p["garis"]),
                    baris_singkat("Maks sangat aman", logika.format_rupiah(maks_aman), tebal=True, warna_nilai=p["biru_ios"]),
                ])

            if simulasi["hari_berikutnya"] > 0 and simulasi["jatah_berikutnya_sebelum"] is not None:
                simulasi_items.append(
                    baris_singkat(
                        f"Jatah/hr ({simulasi['hari_berikutnya']} hr) awal",
                        logika.format_rupiah(simulasi["jatah_berikutnya_sebelum"]),
                    )
                )
                if simulasi["jatah_berikutnya_sesudah"] is not None:
                    selisih = simulasi["selisih_berikutnya"]
                    teks_sesudah = logika.format_rupiah(simulasi["jatah_berikutnya_sesudah"])
                    if selisih is not None and selisih < 0:
                        teks_sesudah += f" ({logika.format_rupiah(selisih)})"
                    simulasi_items.append(ft.Divider(height=1, color=p["garis"]))
                    simulasi_items.append(
                        baris_singkat(
                            f"Jatah/hr ({simulasi['hari_berikutnya']} hr) jadi",
                            teks_sesudah,
                            tebal=True,
                            warna_nilai=warna if simulasi["jatah_berikutnya_sesudah"] == 0 else p["biru_ios"],
                        )
                    )
            else:
                simulasi_items.append(ft.Text("Hari terakhir pada periode ini.", size=13, color=p["teks_pudar"]))

            if tampilkan_rekomendasi and status != logika.STATUS_AMAN:
                saran_rows = []
                if maks_aman >= 1.0 and maks_aman < float(nominal):
                    saran_rows.append(
                        ft.OutlinedButton(
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=6,
                                controls=[
                                    ft.Icon(ft.Icons.TUNE_ROUNDED, size=16, color=p["biru_ios"]),
                                    ft.Text(
                                        f"Pakai maks sangat aman ({logika.format_rupiah(maks_aman)})",
                                        size=12.5,
                                        weight=ft.FontWeight.W_600,
                                        color=p["biru_ios"],
                                    ),
                                ],
                            ),
                            on_click=lambda ev, m=maks_aman: pakai_nominal_maks_aman(m),
                            height=42,
                            style=ft.ButtonStyle(
                                bgcolor=p["biru_muda_ios"],
                                side=ft.BorderSide(0, "transparent"),
                                shape=ft.RoundedRectangleBorder(radius=12),
                            ),
                        )
                    )

                baris_tunda = []
                for selisih_hari in (1, 2):
                    sisa_tunda = int(hari) - selisih_hari
                    if sisa_tunda > 0:
                        _, persen_tunda, status_tunda, _ = logika.cek_kelayakan(
                            float(saldo),
                            sisa_tunda,
                            float(nominal),
                            float(tagihan or 0),
                            0.0,
                        )
                        _, warna_tunda, _, _ = p["gaya"][status_tunda]
                        label_hari = "Besok (+1 hr)" if selisih_hari == 1 else "Lusa (+2 hr)"
                        baris_tunda.append(
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(
                                        f"Tunda ke {label_hari.lower()} ({sisa_tunda} hr)",
                                        size=12.5,
                                        color=p["teks_pudar"],
                                    ),
                                    ft.Text(
                                        f"{logika.format_persen(persen_tunda)} • {status_tunda.split('/')[0].strip()}",
                                        size=12.5,
                                        weight=ft.FontWeight.W_700,
                                        color=warna_tunda,
                                    ),
                                ],
                            )
                        )

                if saran_rows or baris_tunda:
                    rekomendasi_controls.append(
                        kartu_ios(
                            p,
                            ft.Column(
                                spacing=8,
                                controls=[
                                    header_grup_ios(p, "Saran & simulasi tunda", ft.Icons.LIGHTBULB_OUTLINE_ROUNDED),
                                    *saran_rows,
                                    *baris_tunda,
                                ],
                            ),
                        )
                    )
        else:
            simulasi_items.append(ft.Text("Detail sisa hari tidak tersedia pada riwayat lama.", size=13, color=p["teks_pudar"]))

        sub_atas = f"{nama} • {kategori}" if nama else kategori

        return ft.Column(
            spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Container(
                    bgcolor=latar,
                    border_radius=16,
                    padding=16,
                    border=ft.Border.all(1.2, warna),
                    animate=ft.Animation(260, ft.AnimationCurve.EASE_OUT),
                    content=ft.Column(
                        spacing=10,
                        controls=[
                            ft.Row(
                                spacing=12,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Icon(ikon, color=warna, size=32),
                                    ft.Column(
                                        expand=True,
                                        spacing=1,
                                        controls=[
                                            ft.Text(sub_atas, size=12.5, color=p["teks_pudar"]),
                                            ft.Text(status, size=16, weight=ft.FontWeight.W_700, color=warna),
                                        ],
                                    ),
                                    ft.Text(logika.format_persen(persen), size=18, weight=ft.FontWeight.W_800, color=warna),
                                ],
                            ),
                            gauge_berzona(p, persen, warna),
                            ft.Text(pesan, size=13.5, color=p["teks"]),
                        ],
                    ),
                ),
                *rekomendasi_controls,
                kartu_ios(p, ft.Column(spacing=8, controls=rincian_items)),
                kartu_ios(p, ft.Column(spacing=8, controls=simulasi_items)),
            ],
        )

    def buat_area_hasil():
        p = palet()
        if hasil_terakhir is None:
            isi_hasil = ft.Container(
                key="hasil_kosong",
                content=ft.Column(
                    spacing=12,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        kartu_ios(
                            p,
                            ft.Column(
                                spacing=8,
                                controls=[
                                    header_grup_ios(p, "Panduan cepat", ft.Icons.INFO_OUTLINE_ROUNDED),
                                    ft.Text("Pilih preset atau isi saldo, tagihan, dan sisa hari, lalu tekan Cek Kelayakan.", size=13.5, color=p["teks"]),
                                ],
                            ),
                        )
                    ],
                ),
            )
        else:
            nama, kategori, saldo, hari, nominal, hasil, tagihan, sudah_hari_ini = hasil_terakhir
            blok = susun_blok_hasil(
                nama,
                kategori,
                saldo,
                hari,
                nominal,
                tagihan,
                sudah_hari_ini,
                hasil_override=hasil,
                tampilkan_rekomendasi=True,
            )
            isi_hasil = ft.Container(
                key=f"hasil_{hasil[2]}_{round(nominal)}_{len(riwayat)}",
                content=blok,
            )

        kontainer_hasil = ft.Container(
            key="bagian_hasil",
            content=ft.AnimatedSwitcher(
                duration=280,
                switch_in_curve=ft.AnimationCurve.EASE_OUT,
                switch_out_curve=ft.AnimationCurve.EASE_IN,
                transition=ft.AnimatedSwitcherTransition.FADE,
                content=isi_hasil,
            ),
        )
        ref_area_hasil["container"] = kontainer_hasil
        return kontainer_hasil

    def buka_popup_detail_riwayat(item):
        p = palet()
        blok_detail = susun_blok_hasil(
            item.get("nama") or "",
            item.get("kategori") or "Lainnya",
            item.get("saldo"),
            item.get("hari"),
            item.get("nominal") or 0,
            item.get("tagihan") or 0,
            item.get("hari_ini") or 0,
            pesan_override=item.get("pesan") or None,
        )

        tambahan_info = []
        if item.get("waktu"):
            tambahan_info.append(f"Waktu: {item['waktu']}")
        if item.get("catatan"):
            tambahan_info.append(f"Catatan: {item['catatan']}")

        konten_popup = [blok_detail]
        if tambahan_info:
            konten_popup.append(
                ft.Text(
                    "  •  ".join(tambahan_info),
                    size=12,
                    color=p["teks_pudar"],
                )
            )

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=p["latar"],
                shape=ft.RoundedRectangleBorder(radius=18),
                title_padding=ft.Padding.only(left=18, right=10, top=12, bottom=4),
                content_padding=ft.Padding.only(left=14, right=14, top=6, bottom=14),
                title=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text("Detail riwayat", size=17, weight=ft.FontWeight.W_700, color=p["teks"]),
                        ft.IconButton(
                            icon=ft.Icons.CLOSE_ROUNDED,
                            icon_color=p["teks_pudar"],
                            tooltip="Tutup",
                            on_click=lambda ev: page.pop_dialog(),
                        ),
                    ],
                ),
                content=ft.Container(
                    width=520,
                    content=ft.Column(
                        scroll=ft.ScrollMode.AUTO,
                        tight=True,
                        spacing=10,
                        controls=konten_popup,
                    ),
                ),
                actions=[
                    ft.TextButton(
                        "Edit riwayat",
                        on_click=lambda ev, it=item: (page.pop_dialog(), buka_dialog_edit_riwayat(it)),
                    ),
                    ft.FilledButton(
                        "Pakai ulang",
                        on_click=lambda ev, it=item: (page.pop_dialog(), pakai_ulang_riwayat(it)),
                        style=ft.ButtonStyle(bgcolor=p["biru_ios"], color="#FFFFFF"),
                    ),
                ],
            )
        )

    def buat_halaman_cek(lebar):
        ref_ringkasan_jatah["container"] = None
        ref_ringkasan_jatah["teks"] = None
        ref_field_nominal["control"] = None
        ref_area_hasil["container"] = None

        p = palet()
        f_saldo = buat_field("Sisa saldo (Rp)", "saldo", hint="contoh: 1.500.000", ikon=ft.Icons.ACCOUNT_BALANCE_WALLET_OUTLINED, angka=True)
        f_tagihan = buat_field("Tagihan tetap yang belum dibayar", "tagihan", hint="opsional, mis. sewa kos 600.000", ikon=ft.Icons.RECEIPT_LONG_OUTLINED, angka=True)
        f_hari = buat_field("Sisa hari sampai akhir bulan", "hari", hint="contoh: 15", ikon=ft.Icons.CALENDAR_TODAY_OUTLINED, angka=True, expand=True)
        f_hari_ini = buat_field("Sudah belanja hari ini (Rp)", "hari_ini", hint="opsional, kosongkan jika belum", ikon=ft.Icons.PAYMENTS_OUTLINED, angka=True)
        f_nominal = buat_field("Nominal belanja (Rp)", "nominal", hint="contoh: 40.000", ikon=ft.Icons.SHOPPING_BAG_OUTLINED, angka=True, ref_simpan=ref_field_nominal)
        f_catatan = buat_field("Catatan (opsional)", "catatan", ikon=ft.Icons.STICKY_NOTE_2_OUTLINED, max_len=40)

        dd_kategori = ft.Dropdown(
            label="Kategori",
            value=state_form["kategori"] if state_form["kategori"] in KATEGORI else KATEGORI[0],
            expand=True,
            width=float("inf"),
            leading_icon=ft.Icons.GRID_VIEW_OUTLINED,
            on_select=saat_ubah_kategori,
            filled=True,
            fill_color=p["latar_input"],
            border=buat_border_input(p["garis"], p["biru_ios"]),
            text_style=ft.TextStyle(size=14, weight=ft.FontWeight.W_500, color=p["teks"]),
            content_padding=ft.Padding.symmetric(horizontal=14, vertical=14),
            options=[ft.DropdownOption(key=k, text=k) for k in KATEGORI],
        )

        btn_auto = ft.OutlinedButton(
            content=ft.Text("Isi otomatis", size=13, weight=ft.FontWeight.W_600, color=p["biru_ios"], max_lines=1, no_wrap=True),
            on_click=isi_otomatis_hari,
            height=48,
            expand=lebar < 420,
            style=ft.ButtonStyle(
                bgcolor=p["biru_muda_ios"],
                side=ft.BorderSide(0, "transparent"),
                padding=ft.Padding.symmetric(horizontal=14, vertical=0),
                shape=ft.RoundedRectangleBorder(radius=12),
                animation_duration=200,
            ),
        )

        bagian_hari = (
            ft.Column(spacing=10, controls=[ft.Row(controls=[f_hari]), ft.Row(controls=[btn_auto])])
            if lebar < 420
            else ft.Row(vertical_alignment=ft.CrossAxisAlignment.START, spacing=8, controls=[f_hari, ft.Container(width=132, content=btn_auto)])
        )

        ringkasan_jatah = buat_ringkasan_jatah()
        kondisi_controls = [
            header_grup_ios(p, "Kondisi keuangan", ft.Icons.WALLET_ROUNDED),
            f_saldo,
            f_tagihan,
            bagian_hari,
            ringkasan_jatah,
        ]

        kartu_kondisi = kartu_ios(p, ft.Column(spacing=12, controls=kondisi_controls))
        kartu_rencana = kartu_ios(
            p,
            ft.Column(
                spacing=12,
                controls=[
                    header_grup_ios(p, "Rencana belanja", ft.Icons.SHOPPING_BAG_ROUNDED),
                    dd_kategori,
                    f_hari_ini,
                    f_nominal,
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        run_spacing=8,
                        controls=[
                            ft.Container(
                                on_click=pilih_nominal_cepat(n),
                                bgcolor=p["biru_muda_ios"],
                                border_radius=18,
                                padding=ft.Padding.symmetric(horizontal=13, vertical=7),
                                ink=True,
                                animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
                                content=ft.Text(format_ribuan(str(n)), size=12.5, weight=ft.FontWeight.W_600, color=p["biru_ios"]),
                            )
                            for n in NOMINAL_CEPAT
                        ],
                    ),
                    f_catatan,
                ],
            ),
        )

        kartu_preset = kartu_profil_preset(
            p,
            semua_preset(),
            preset_aktif_id,
            pesan_status_preset,
            on_pilih_preset=pilih_preset,
            on_hapus_preset=hapus_preset,
            on_buka_dialog=lambda e: buka_dialog_simpan_preset(
                page, p, semua_preset(), preset_aktif_id, state_form, simpan_preset_baru
            ),
        )

        btn_cek = ft.FilledButton(
            content=ft.Row(
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
                controls=[
                    ft.Icon(ft.Icons.FACT_CHECK_ROUNDED, size=19, color="#FFFFFF"),
                    ft.Text("Cek Kelayakan", size=15, weight=ft.FontWeight.W_600, color="#FFFFFF"),
                ],
            ),
            on_click=cek_kelayakan,
            height=46 if lebar >= 900 else 52,
            expand=True,
            style=ft.ButtonStyle(
                bgcolor=p["biru_ios"],
                shape=ft.RoundedRectangleBorder(radius=14),
                animation_duration=200,
            ),
        )
        btn_kosong = ft.OutlinedButton(
            content=ft.Text("Kosongkan isian", size=14.5, weight=ft.FontWeight.W_600, color=p["teks_pudar"]),
            on_click=kosongkan_isian,
            height=46,
            expand=True,
            style=ft.ButtonStyle(
                bgcolor=p["permukaan"],
                side=ft.BorderSide(1, p["garis"]),
                shape=ft.RoundedRectangleBorder(radius=14),
                animation_duration=200,
            ),
        )
        area_hasil = buat_area_hasil()

        if lebar >= 900:
            return ft.Column(
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.START,
                        spacing=18,
                        controls=[
                            ft.Container(
                                expand=1,
                                content=ft.Column(
                                    spacing=12,
                                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                    controls=[kartu_preset, kartu_kondisi, ft.Row(spacing=10, controls=[btn_cek, btn_kosong]), kartu_rencana],
                                ),
                            ),
                            ft.Container(
                                expand=1,
                                content=ft.Column(
                                    spacing=12,
                                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                    controls=[area_hasil],
                                ),
                            ),
                        ],
                    ),
                    ft.Container(height=20),
                ],
            )

        return ft.Column(
            spacing=14,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                kartu_preset,
                kartu_kondisi,
                kartu_rencana,
                ft.Row(controls=[btn_cek]),
                ft.Row(controls=[btn_kosong]),
                area_hasil,
                ft.Container(height=28),
            ],
        )

    async def hapus_item_riwayat(id_item):
        riwayat[:] = [r for r in riwayat if r["id"] != id_item]
        await simpan_json(KUNCI_RIWAYAT, riwayat)
        rakit_halaman(page.width or 390)
        page.update()

    async def hapus_semua_riwayat(e):
        page.pop_dialog()
        riwayat.clear()
        await simpan_json(KUNCI_RIWAYAT, riwayat)
        rakit_halaman(page.width or 390)
        page.update()

    def minta_hapus_semua(e):
        p = palet()
        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=p["permukaan"],
                shape=ft.RoundedRectangleBorder(radius=16),
                title=ft.Text("Hapus semua riwayat?", weight=ft.FontWeight.W_700, color=p["teks"]),
                content=ft.Text("Semua hasil pengecekan akan dihapus dan tidak bisa dikembalikan.", color=p["teks_pudar"]),
                actions=[
                    ft.TextButton("Batal", on_click=lambda ev: page.pop_dialog()),
                    ft.TextButton("Hapus semua", on_click=hapus_semua_riwayat, style=ft.ButtonStyle(color=p["gaya"][logika.STATUS_BAHAYA][1])),
                ],
            )
        )

    def buat_halaman_riwayat(lebar):
        p = palet()
        gaya = p["gaya"]
        if not riwayat:
            return ft.Column(
                controls=[
                    kartu_ios(
                        p,
                        ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=10,
                            controls=[
                                ft.Icon(ft.Icons.HISTORY_ROUNDED, size=52, color=p["biru_ios"]),
                                ft.Text("Belum ada riwayat", size=17, weight=ft.FontWeight.W_700, color=p["teks"]),
                                ft.Text("Hasil pengecekan akan tersimpan otomatis di sini.", size=14, color=p["teks_pudar"]),
                            ],
                        ),
                        padding=28,
                    )
                ]
            )

        hitung = {"aman": 0, "waspada": 0, "peringatan": 0, "bahaya": 0}
        per_kat = {}
        total = 0.0

        for r in riwayat:
            hitung[gaya[r["status"]][0]] += 1
            total += r["nominal"]
            kat = r.get("kategori") or "Lainnya"
            j_kat, n_kat = per_kat.get(kat, (0.0, 0))
            per_kat[kat] = (j_kat + r["nominal"], n_kat + 1)

        def buat_kartu_riwayat(r):
            _, warna, latar, ikon = gaya[r["status"]]
            return ft.Container(
                on_click=lambda e, item=r: buka_popup_detail_riwayat(item),
                bgcolor=p["permukaan"],
                border_radius=16,
                padding=14,
                border=ft.Border.all(0.8, p["garis"]),
                ink=True,
                animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                shadow=ft.BoxShadow(
                    blur_radius=12,
                    spread_radius=-2,
                    color=p["bayangan"],
                    offset=ft.Offset(0, 3),
                ),
                content=ft.Column(
                    spacing=8,
                    controls=[
                        ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.START,
                            controls=[
                                ft.Column(
                                    expand=True,
                                    spacing=2,
                                    controls=[
                                        ft.Text(logika.format_rupiah(r["nominal"]), size=17, weight=ft.FontWeight.W_700, color=p["teks"]),
                                        ft.Text(
                                            logika.format_persen(r["persen"])
                                            if r.get("persen") is not None
                                            else "Saldo tidak cukup untuk tagihan",
                                            size=13,
                                            color=p["teks_pudar"],
                                        ),
                                    ],
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.EDIT_NOTE_ROUNDED,
                                    icon_color=p["teks_pudar"],
                                    tooltip="Edit riwayat",
                                    on_click=lambda e, item=r: buka_dialog_edit_riwayat(item),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                                    icon_color=gaya[logika.STATUS_BAHAYA][1],
                                    tooltip="Hapus",
                                    on_click=lambda e, i=r["id"]: asyncio.create_task(hapus_item_riwayat(i)),
                                ),
                            ],
                        ),
                        ft.Container(
                            bgcolor=latar,
                            border_radius=10,
                            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                            content=ft.Row(spacing=8, controls=[ft.Icon(ikon, color=warna, size=19), ft.Text(r["status"], size=13, weight=ft.FontWeight.W_600, color=warna, expand=True)]),
                        ),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(
                                    f"{r['kategori']}  •  {r['waktu']}",
                                    size=12.5,
                                    color=p["teks_pudar"],
                                    expand=True,
                                ),
                                ft.TextButton(
                                    content=ft.Row(
                                        tight=True,
                                        spacing=4,
                                        controls=[
                                            ft.Icon(ft.Icons.REPLAY_ROUNDED, size=15, color=p["biru_ios"]),
                                            ft.Text("Pakai ulang", size=12, weight=ft.FontWeight.W_600, color=p["biru_ios"]),
                                        ],
                                    ),
                                    on_click=lambda e, item=r: pakai_ulang_riwayat(item),
                                    style=ft.ButtonStyle(
                                        bgcolor=p["biru_muda_ios"],
                                        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                        shape=ft.RoundedRectangleBorder(radius=10),
                                    ),
                                ),
                            ],
                        ),
                        ft.Text(f"Catatan: {r['catatan']}", size=13, color=p["teks"], visible=bool(r.get("catatan"))),
                    ],
                ),
            )

        def cocok_pencarian(r, q):
            if not q:
                return True
            q_angka = q.replace(".", "").replace(",", "").replace("rp", "").strip()
            nominal_str = str(int(round(float(r.get("nominal") or 0))))
            nominal_fmt = logika.format_rupiah(r.get("nominal") or 0).lower()
            gabungan = " ".join([
                str(r.get("catatan") or ""),
                str(r.get("kategori") or ""),
                str(r.get("status") or ""),
                str(r.get("nama") or ""),
                str(r.get("waktu") or ""),
                nominal_fmt,
            ]).lower()
            if q in gabungan:
                return True
            if q_angka and q_angka.isdigit() and q_angka in nominal_str:
                return True
            return False

        def susun_kontrol_daftar_riwayat(q):
            hasil_cari = [r for r in riwayat if cocok_pencarian(r, q)]
            if not hasil_cari:
                return [
                    kartu_ios(
                        p,
                        ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=6,
                            controls=[
                                ft.Icon(ft.Icons.SEARCH_OFF_ROUNDED, size=36, color=p["teks_pudar"]),
                                ft.Text("Tidak ada riwayat yang cocok", size=14.5, weight=ft.FontWeight.W_600, color=p["teks"]),
                                ft.Text(f"Kata kunci: \"{q}\"", size=12.5, color=p["teks_pudar"]),
                            ],
                        ),
                        padding=20,
                    )
                ]

            kartu_item = [buat_kartu_riwayat(r) for r in hasil_cari]
            if lebar >= 900:
                baris = []
                for i in range(0, len(kartu_item), 2):
                    baris.append(
                        ft.Row(
                            spacing=14,
                            vertical_alignment=ft.CrossAxisAlignment.START,
                            controls=[
                                ft.Container(expand=1, content=kartu_item[i]),
                                ft.Container(expand=1, content=kartu_item[i + 1] if i + 1 < len(kartu_item) else ft.Container()),
                            ],
                        )
                    )
                return baris
            return kartu_item

        daftar_riwayat_col = ft.Column(
            key="daftar_riwayat",
            spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=susun_kontrol_daftar_riwayat(kata_kunci_riwayat),
        )

        async def gulir_ke_bawah_riwayat():
            if kolom_scroll_aktif is None:
                return
            await asyncio.sleep(0.12)
            try:
                await kolom_scroll_aktif.scroll_to(
                    key="daftar_riwayat",
                    duration=380,
                    curve=ft.AnimationCurve.EASE_OUT_CUBIC,
                )
            except Exception:
                try:
                    await kolom_scroll_aktif.scroll_to(
                        offset=-1,
                        duration=380,
                        curve=ft.AnimationCurve.EASE_OUT_CUBIC,
                    )
                except Exception:
                    pass

        def bersihkan_cari(e):
            nonlocal kata_kunci_riwayat
            kata_kunci_riwayat = ""
            input_cari.value = ""
            input_cari.suffix_icon = None
            input_cari.update()
            daftar_riwayat_col.controls = susun_kontrol_daftar_riwayat("")
            daftar_riwayat_col.update()

        def buat_tombol_bersihkan():
            return ft.IconButton(
                icon=ft.Icons.CLOSE_ROUNDED,
                icon_size=18,
                icon_color=p["teks_pudar"],
                tooltip="Hapus pencarian",
                on_click=bersihkan_cari,
            )

        def saat_cari_berubah(e):
            nonlocal kata_kunci_riwayat
            kata_kunci_riwayat = (e.control.value or "").strip().lower()
            input_cari.suffix_icon = buat_tombol_bersihkan() if kata_kunci_riwayat else None
            input_cari.update()
            daftar_riwayat_col.controls = susun_kontrol_daftar_riwayat(kata_kunci_riwayat)
            daftar_riwayat_col.update()

        input_cari = ft.TextField(
            hint_text="Cari catatan, kategori, status, atau nominal...",
            value=kata_kunci_riwayat,
            prefix_icon=ft.Icons.SEARCH_ROUNDED,
            suffix_icon=buat_tombol_bersihkan() if kata_kunci_riwayat else None,
            on_change=saat_cari_berubah,
            on_submit=lambda e: asyncio.create_task(gulir_ke_bawah_riwayat()),
            filled=True,
            fill_color=p["permukaan"],
            border=buat_border_input(p["garis"], p["biru_ios"], radius=14, lebar_fokus=1.6),
            text_style=ft.TextStyle(size=14, color=p["teks"]),
            hint_style=ft.TextStyle(size=13.5, color=p["teks_pudar"]),
            content_padding=ft.Padding.symmetric(horizontal=14, vertical=10),
        )

        def mini_stat(label, kunci, st_key):
            _, warna, latar, _ = gaya[st_key]
            return ft.Container(
                expand=True,
                bgcolor=latar,
                border_radius=12,
                padding=8,
                content=ft.Column(
                    spacing=1,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(str(hitung[kunci]), size=19, weight=ft.FontWeight.W_700, color=warna),
                        ft.Text(label, size=12, color=p["teks_pudar"]),
                    ],
                ),
            )

        controls = [
            kartu_ios(
                p,
                ft.Column(
                    spacing=10,
                    controls=[
                        header_grup_ios(p, "Ringkasan", ft.Icons.PIE_CHART_OUTLINE_ROUNDED),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Total pengecekan", color=p["teks_pudar"]), ft.Text(str(len(riwayat)), weight=ft.FontWeight.W_600, color=p["teks"])]),
                        ft.Divider(height=1, color=p["garis"]),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Total nominal", color=p["teks_pudar"]), ft.Text(logika.format_rupiah(total), weight=ft.FontWeight.W_700, color=p["teks"])]),
                        ft.Row(
                            spacing=6,
                            controls=[
                                mini_stat("Aman", "aman", logika.STATUS_AMAN),
                                mini_stat("Waspada", "waspada", logika.STATUS_WASPADA),
                                mini_stat("Peringatan", "peringatan", logika.STATUS_PERINGATAN),
                                mini_stat("Bahaya", "bahaya", logika.STATUS_BAHAYA),
                            ],
                        ),
                    ],
                ),
            ),
            kartu_ios(
                p,
                ft.Column(
                    spacing=10,
                    controls=[
                        header_grup_ios(p, "Per kategori", ft.Icons.CATEGORY_OUTLINED),
                        *[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(f"{k} ({n}x)", size=13.5, weight=ft.FontWeight.W_600, color=p["teks"]),
                                    ft.Text(f"{logika.format_rupiah(j)} • {(j / total * 100 if total else 0):.0f}%", size=13, color=p["teks_pudar"]),
                                ],
                            )
                            for k, (j, n) in sorted(per_kat.items(), key=lambda x: x[1][0], reverse=True)
                        ],
                    ],
                ),
            ),
            ft.OutlinedButton(
                content=ft.Text("Hapus semua", size=14.5, weight=ft.FontWeight.W_600, color=gaya[logika.STATUS_BAHAYA][1]),
                on_click=minta_hapus_semua,
                height=46,
                style=ft.ButtonStyle(bgcolor=p["permukaan"], side=ft.BorderSide(1, p["garis"]), shape=ft.RoundedRectangleBorder(radius=14)),
            ),
            input_cari,
            daftar_riwayat_col,
            ft.Container(height=28),
        ]
        return ft.Column(spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=controls)

    def buat_halaman_info():
        p = palet()

        def chip_rumus(teks):
            return ft.Container(
                bgcolor=p["latar_input"],
                border_radius=10,
                padding=ft.Padding.symmetric(horizontal=10, vertical=7),
                border=ft.Border.all(0.6, p["garis"]),
                content=ft.Text(
                    teks,
                    size=12,
                    weight=ft.FontWeight.W_600,
                    color=p["teks"],
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            )

        def baris_zona_ringkas(rentang, judul_pendek, st_key):
            _, warna, _, ikon = p["gaya"][st_key]
            return ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ikon, color=warna, size=16),
                    ft.Text(
                        rentang,
                        size=12,
                        weight=ft.FontWeight.W_700,
                        color=warna,
                        width=54,
                        max_lines=1,
                    ),
                    ft.Text(
                        judul_pendek,
                        size=12.5,
                        weight=ft.FontWeight.W_600,
                        color=p["teks"],
                        expand=True,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                ],
            )

        def langkah(nomor, teks):
            return ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.START,
                spacing=10,
                controls=[
                    ft.Container(
                        width=22, height=22, border_radius=11, bgcolor=p["biru_muda_ios"],
                        alignment=ft.Alignment.CENTER,
                        content=ft.Text(str(nomor), size=11.5, weight=ft.FontWeight.W_700, color=p["biru_ios"]),
                    ),
                    ft.Text(teks, size=12.5, color=p["teks"], expand=True),
                ],
            )

        def tombol_tautan(label, ikon, url, utama):
            ada = bool(url)
            return ft.Button(
                label,
                icon=ikon,
                disabled=not ada,
                tooltip=None if ada else "Tautan belum diisi (app/konfigurasi.py)",
                bgcolor=p["biru_ios"] if utama else p["biru_muda_ios"],
                color="#FFFFFF" if utama else p["biru_ios"],
                height=44,
                on_click=(lambda e, u=url: page.run_task(peluncur.launch_url, u)) if ada else None,
            )

        kartu_pasang = kartu_ios(
            p,
            ft.Column(
                spacing=10,
                controls=[
                    header_grup_ios(p, "Pasang SmartBudget", ft.Icons.INSTALL_MOBILE_ROUNDED),
                    ft.Text(
                        "Pasang di layar utama HP supaya tidak perlu membuka website setiap kali.",
                        size=12.5, color=p["teks_pudar"],
                    ),
                    ft.Text("Android (Chrome)", size=13, weight=ft.FontWeight.W_700, color=p["teks"]),
                    langkah(1, "Buka SmartBudget di Chrome."),
                    langkah(2, "Ketuk menu ⋮ di pojok kanan atas."),
                    langkah(3, "Pilih Instal aplikasi (atau Tambahkan ke layar utama)."),
                    ft.Text("iPhone (Safari)", size=13, weight=ft.FontWeight.W_700, color=p["teks"]),
                    langkah(1, "Buka SmartBudget di Safari."),
                    langkah(2, "Ketuk tombol Bagikan."),
                    langkah(3, "Pilih Tambahkan ke Layar Utama."),
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        run_spacing=8,
                        controls=[
                            tombol_tautan("Unduh APK (Android)", ft.Icons.ANDROID_ROUNDED, konfigurasi.URL_APK, True),
                            tombol_tautan("Buka versi web", ft.Icons.PUBLIC_ROUNDED, konfigurasi.URL_WEB, False),
                        ],
                    ),
                ],
            ),
        )

        return ft.Column(
            spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                kartu_ios(
                    p,
                    ft.Column(
                        spacing=10,
                        controls=[
                            ft.Row(
                                spacing=12,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    logo_s(p, 48),
                                    ft.Column(
                                        spacing=1,
                                        expand=True,
                                        controls=[
                                            ft.Text("SmartBudget", size=19, weight=ft.FontWeight.W_700, color=p["teks"]),
                                            ft.Text("Cek dulu, baru belanja • v1.1.0", size=12.5, color=p["teks_pudar"]),
                                        ],
                                    ),
                                ],
                            ),
                            ft.Row(
                                spacing=6,
                                wrap=True,
                                controls=[
                                    ft.Container(
                                        bgcolor=p["biru_muda_ios"],
                                        border_radius=999,
                                        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                        content=ft.Row(
                                            tight=True,
                                            spacing=5,
                                            controls=[
                                                ft.Icon(ft.Icons.OFFLINE_BOLT_OUTLINED, size=14, color=p["biru_ios"]),
                                                ft.Text("Lokal & offline", size=11.5, weight=ft.FontWeight.W_600, color=p["biru_ios"]),
                                            ],
                                        ),
                                    ),
                                    ft.Container(
                                        bgcolor=p["latar_input"],
                                        border_radius=999,
                                        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                        content=ft.Text("Tanpa akun", size=11.5, weight=ft.FontWeight.W_600, color=p["teks_pudar"]),
                                    ),
                                ],
                            ),
                        ],
                    ),
                ),
                kartu_ios(
                    p,
                    ft.Column(
                        spacing=8,
                        controls=[
                            header_grup_ios(p, "Zona & status", ft.Icons.LINEAR_SCALE_ROUNDED),
                            gauge_berzona(p, 45.0, p["gaya"][logika.STATUS_AMAN][1]),
                            ft.Divider(height=1, color=p["garis"]),
                            baris_zona_ringkas("≤ 80%", "Sangat Aman", logika.STATUS_AMAN),
                            baris_zona_ringkas("80–100%", "Waspada", logika.STATUS_WASPADA),
                            baris_zona_ringkas("100–150%", "Peringatan", logika.STATUS_PERINGATAN),
                            baris_zona_ringkas("> 150%", "Bahaya / tagihan terganggu", logika.STATUS_BAHAYA),
                        ],
                    ),
                ),
                kartu_ios(
                    p,
                    ft.Column(
                        spacing=6,
                        controls=[
                            header_grup_ios(p, "Rumus inti", ft.Icons.CALCULATE_OUTLINED),
                            chip_rumus("Dana bebas = Saldo - Tagihan"),
                            chip_rumus("Batas/hr = Dana bebas / Sisa hari"),
                            chip_rumus("% = (Hari ini + Belanja) / Batas/hr"),
                        ],
                    ),
                ),
                kartu_ios(
                    p,
                    ft.Column(
                        spacing=3,
                        controls=[
                            header_grup_ios(p, "Pembuat", ft.Icons.PERSON_OUTLINE_ROUNDED),
                            ft.Text("Fatima Azzahra", size=14, weight=ft.FontWeight.W_600, color=p["teks"]),
                            ft.Text("NIM 73010260113 • UIN Salatiga", size=12.5, color=p["teks_pudar"]),
                        ],
                    ),
                ),
                kartu_pasang,
                ft.Container(height=28),
            ],
        )

    async def toggle_tema(e=None):
        nonlocal mode_gelap
        mode_gelap = not mode_gelap
        terapkan_tema()
        await simpan_json(KUNCI_TEMA, mode_gelap)
        rakit_halaman(page.width or 390)
        page.update()

    def rakit_halaman(lebar):
        nonlocal kolom_scroll_aktif
        p = palet()
        if not nama_profil or sedang_ubah_nama:
            page.controls.clear()
            page.add(layar_nama(p, isian_nama, bool(nama_profil), simpan_nama, batal_nama))
            return
        state_form["nama"] = nama_profil  # nama selalu dari profil
        judul_list = [
            ("Cek kelayakan", "Pastikan belanja Anda masih aman"),
            ("Riwayat", "Hasil pengecekan Anda"),
            ("Info", "Tentang SmartBudget"),
            ("Beranda", "Selamat datang di SmartBudget"),
        ]
        teks_judul, teks_sub = judul_list[indeks_aktif]

        tombol_tema = ft.IconButton(
            icon=ft.Icons.LIGHT_MODE_ROUNDED if mode_gelap else ft.Icons.DARK_MODE_ROUNDED,
            icon_color=p["biru_ios"],
            bgcolor=p["biru_muda_ios"],
            tooltip="Mode Terang" if mode_gelap else "Mode Gelap",
            on_click=lambda e: asyncio.create_task(toggle_tema(e)),
        )

        def buat_avatar(ukuran):
            """Lingkaran berisi huruf pertama nama; klik untuk mengubah nama."""
            huruf = (nama_profil.strip()[:1] or "?").upper()
            return ft.Container(
                on_click=ubah_nama,
                tooltip="Ubah nama",
                width=ukuran,
                height=ukuran,
                border_radius=ukuran / 2,
                ink=True,
                alignment=ft.Alignment.CENTER,
                bgcolor=p["biru_ios"],
                content=ft.Text(huruf, size=ukuran * 0.42, weight=ft.FontWeight.W_600, color="#FFFFFF"),
            )

        def toggle_sidebar(e=None):
            nonlocal sidebar_terbuka
            sidebar_terbuka = not sidebar_terbuka
            rakit_halaman(page.width or 390)
            page.update()

        tampil_sidebar = lebar >= 900 and sidebar_terbuka
        nav_rail = [
            (3, "Beranda", ft.Icons.HOME_OUTLINED, ft.Icons.HOME_ROUNDED),
            (0, "Cek Kelayakan", ft.Icons.FACT_CHECK_OUTLINED, ft.Icons.FACT_CHECK_ROUNDED),
            (1, "Riwayat", ft.Icons.HISTORY_ROUNDED, ft.Icons.HISTORY_ROUNDED),
            (2, "Info", ft.Icons.INFO_OUTLINE_ROUNDED, ft.Icons.INFO_ROUNDED),
        ]

        sidebar_isi = ft.Column(
            expand=True,
            spacing=6,
            controls=[
                ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        logo_s(p, 34),
                        ft.Column(
                            spacing=0,
                            expand=True,
                            controls=[
                                ft.Text("SmartBudget", size=15.5, weight=ft.FontWeight.W_700, color=p["teks"]),
                                ft.Text("v1.1.0", size=11, color=p["teks_pudar"]),
                            ],
                        ),
                        ft.IconButton(
                            icon=ft.Icons.CHEVRON_LEFT_ROUNDED,
                            icon_size=20,
                            icon_color=p["teks_pudar"],
                            bgcolor=p["latar_input"],
                            tooltip="Tutup sidebar",
                            on_click=toggle_sidebar,
                        ),
                    ],
                ),
                ft.Container(height=8),
                *[
                    ft.Container(
                        on_click=lambda e, i=idx: tampil(i),
                        ink=True,
                        border_radius=12,
                        bgcolor=p["biru_muda_ios"] if idx == indeks_aktif else "transparent",
                        padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                        animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
                        content=ft.Row(
                            spacing=10,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Icon(
                                    icn_on if idx == indeks_aktif else icn_off,
                                    size=19,
                                    color=p["biru_ios"] if idx == indeks_aktif else p["teks_pudar"],
                                ),
                                ft.Text(
                                    lbl,
                                    size=13.5,
                                    weight=ft.FontWeight.W_700 if idx == indeks_aktif else ft.FontWeight.W_500,
                                    color=p["biru_ios"] if idx == indeks_aktif else p["teks"],
                                ),
                            ],
                        ),
                    )
                    for idx, lbl, icn_off, icn_on in [
                        (3, "Beranda", ft.Icons.HOME_OUTLINED, ft.Icons.HOME_ROUNDED),
                        (0, "Cek Kelayakan", ft.Icons.FACT_CHECK_OUTLINED, ft.Icons.FACT_CHECK_ROUNDED),
                        (1, "Riwayat", ft.Icons.HISTORY_ROUNDED, ft.Icons.HISTORY_ROUNDED),
                        (2, "Info", ft.Icons.INFO_OUTLINE_ROUNDED, ft.Icons.INFO_ROUNDED),
                    ]
                ],
                ft.Container(expand=True),
                ft.Container(
                    on_click=ubah_nama,
                    ink=True,
                    border_radius=12,
                    padding=ft.Padding.symmetric(horizontal=8, vertical=8),
                    content=ft.Row(
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            buat_avatar(38),
                            ft.Column(
                                spacing=0,
                                expand=True,
                                controls=[
                                    ft.Text(nama_profil, size=13.5, weight=ft.FontWeight.W_700,
                                            color=p["teks"], max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                    ft.Text("Ketuk untuk ubah nama", size=11, color=p["teks_pudar"]),
                                ],
                            ),
                        ],
                    ),
                ),
            ],
        )

        def ikon_rail(idx, lbl, icn_off, icn_on):
            aktif = idx == indeks_aktif
            return ft.Container(
                on_click=lambda e, i=idx: tampil(i),
                tooltip=lbl,
                width=44,
                height=44,
                border_radius=22,
                ink=True,
                alignment=ft.Alignment.CENTER,
                bgcolor=p["biru_muda_ios"] if aktif else "transparent",
                animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
                content=ft.Icon(
                    icn_on if aktif else icn_off,
                    size=22,
                    color=p["biru_ios"] if aktif else p["teks"],
                ),
            )

        rail_isi = ft.Column(
            expand=True,
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Container(
                    on_click=toggle_sidebar,
                    tooltip="Buka sidebar",
                    border_radius=22,
                    ink=True,
                    content=logo_s(p, 44),
                ),
                ft.Container(height=6),
                *[ikon_rail(*item) for item in nav_rail],
                ft.Container(expand=True),
                buat_avatar(40),
            ],
        )

        sidebar_desktop = (
            ft.AnimatedSwitcher(
                duration=260,
                switch_in_curve=ft.AnimationCurve.EASE_OUT,
                switch_out_curve=ft.AnimationCurve.EASE_IN,
                transition=ft.AnimatedSwitcherTransition.FADE,
                content=ft.Container(
                    key=f"sb_{tampil_sidebar}",
                    width=224 if tampil_sidebar else 68,
                    bgcolor=p["permukaan"],
                    border=ft.Border.only(right=ft.BorderSide(0.8, p["garis"])),
                    padding=ft.Padding.only(left=14, right=14, top=16, bottom=18) if tampil_sidebar else ft.Padding.only(left=10, right=10, top=14, bottom=16),
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                    animate=ft.Animation(280, ft.AnimationCurve.EASE_IN_OUT),
                    content=sidebar_isi if tampil_sidebar else rail_isi,
                ),
            )
            if lebar >= 900
            else ft.Container()
        )

        tombol_buka_sidebar = (
            ft.IconButton(
                icon=ft.Icons.MENU_ROUNDED,
                icon_color=p["biru_ios"],
                bgcolor=p["biru_muda_ios"],
                tooltip="Buka sidebar",
                on_click=toggle_sidebar,
            )
            if False  # rail ikon sudah punya logo untuk membuka sidebar
            else ft.Container()
        )

        header = ft.Container(
            bgcolor=p["permukaan"],
            border=ft.Border.only(bottom=ft.BorderSide(0.8, p["garis"])),
            padding=ft.Padding.only(left=18, right=18, top=10, bottom=12),
            animate=ft.Animation(240, ft.AnimationCurve.EASE_IN_OUT),
            content=ft.Row(
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    tombol_buka_sidebar if lebar >= 900 else logo_s(p, 38),
                    ft.Column(
                        spacing=1,
                        expand=True,
                        controls=[
                            *(
                                []
                                if tampil_sidebar  # nama sudah tampil di sidebar penuh
                                else [ft.Text("SmartBudget", size=11.5, weight=ft.FontWeight.W_800, color=p["biru_ios"])]
                            ),
                            ft.Text(teks_judul, size=19, weight=ft.FontWeight.W_700, color=p["teks"]),
                            ft.Text(teks_sub, size=12.5, color=p["teks_pudar"]),
                        ],
                    ),
                    *([buat_avatar(38)] if lebar < 900 else []),  # di HP avatar ada di header
                    tombol_tema,
                ],
            ),
        )

        if indeks_aktif == 3:
            konten_halaman = halaman_beranda(
                p, state_form["nama"], riwayat, saldo_terlihat,
                ubah_saldo_terlihat, tampil, obrolan._buka, ubah_nama, lebar,
            )
        elif indeks_aktif == 0:
            konten_halaman = buat_halaman_cek(lebar)
        elif indeks_aktif == 1:
            konten_halaman = buat_halaman_riwayat(lebar)
        else:
            konten_halaman = buat_halaman_info()

        lebar_maks = min(1140 if lebar >= 900 else 640, max(280, lebar - 28))
        if indeks_aktif == 3:
            lebar_maks = min(1000, lebar_maks)  # beri ruang untuk robot di samping
        konten_animasi = ft.AnimatedSwitcher(
            duration=240,
            switch_in_curve=ft.AnimationCurve.EASE_OUT,
            switch_out_curve=ft.AnimationCurve.EASE_IN,
            transition=ft.AnimatedSwitcherTransition.FADE,
            content=ft.Container(
                key=f"halaman_{indeks_aktif}_{'d' if lebar >= 900 else 'm'}",
                width=lebar_maks,
                content=konten_halaman,
            ),
        )
        kolom_scroll = ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[ft.Container(height=12 if lebar >= 900 else 14), konten_animasi, ft.Container(height=110)],  # ruang agar isi bisa digulir melewati robot
        )
        kolom_scroll_aktif = kolom_scroll

        page.controls.clear()
        page.navigation_bar = None

        nav_items = [
            (3, "Beranda", ft.Icons.HOME_OUTLINED, ft.Icons.HOME_ROUNDED),
            (0, "Cek", ft.Icons.FACT_CHECK_OUTLINED, ft.Icons.FACT_CHECK_ROUNDED),
            (1, "Riwayat", ft.Icons.HISTORY_ROUNDED, ft.Icons.HISTORY_ROUNDED),
            (2, "Info", ft.Icons.INFO_OUTLINE_ROUNDED, ft.Icons.INFO_ROUNDED),
        ]

        def buat_tab_modern(idx, lbl, icn_off, icn_on):
            aktif = idx == indeks_aktif
            return ft.Container(
                expand=True,
                on_click=lambda e, i=idx: tampil(i),
                ink=True,
                border_radius=18,
                bgcolor=p["biru_muda_ios"] if aktif else "transparent",
                padding=ft.Padding.symmetric(vertical=7, horizontal=6),
                alignment=ft.Alignment.CENTER,
                animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
                content=ft.Column(
                    spacing=2,
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(
                            icn_on if aktif else icn_off,
                            size=20,
                            color=p["biru_ios"] if aktif else p["teks_pudar"],
                        ),
                        ft.Text(
                            lbl,
                            size=11.5,
                            weight=ft.FontWeight.W_700 if aktif else ft.FontWeight.W_500,
                            color=p["biru_ios"] if aktif else p["teks_pudar"],
                            max_lines=1,
                            no_wrap=True,
                        ),
                    ],
                ),
            )

        dock_bawah = (
            ft.Container()
            if lebar >= 900
            else ft.Container(
                padding=ft.Padding.only(left=18, right=18, top=6, bottom=12),
                content=ft.Container(
                    bgcolor=p["permukaan"],
                    border_radius=24,
                    padding=ft.Padding.all(5),
                    border=ft.Border.all(0.9, p["garis"]),
                    shadow=ft.BoxShadow(
                        blur_radius=18,
                        spread_radius=-3,
                        color=p["bayangan"],
                        offset=ft.Offset(0, 6),
                    ),
                    content=ft.Row(
                        spacing=4,
                        controls=[
                            buat_tab_modern(idx, lbl, icn_off, icn_on)
                            for idx, lbl, icn_off, icn_on in nav_items
                        ],
                    ),
                ),
            )
        )

        kolom_scroll.controls.append(ft.Container(height=76 if lebar < 900 else 12))

        area_konten_utama = ft.Column(
            expand=True,
            spacing=0,
            controls=[
                header,
                ft.Container(
                    expand=True,
                    bgcolor=p["latar"],
                    padding=ft.Padding.symmetric(horizontal=14),
                    animate=ft.Animation(240, ft.AnimationCurve.EASE_IN_OUT),
                    content=kolom_scroll,
                ),
                dock_bawah,
            ],
        )

        page.add(
            ft.SafeArea(
                expand=True,
                avoid_intrusions_bottom=False,
                content=ft.Stack(expand=True, controls=[ft.Container(
                    expand=True,
                    bgcolor=p["latar"],
                    animate=ft.Animation(240, ft.AnimationCurve.EASE_IN_OUT),
                    content=ft.Row(
                        expand=True,
                        spacing=0,
                        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                        controls=[
                            sidebar_desktop,
                            ft.Container(expand=True, content=area_konten_utama),
                        ],
                    ),
                ), obrolan.lapisan(lebar)]),
            )
        )

    def ubah_nama(e=None):
        nonlocal sedang_ubah_nama
        sedang_ubah_nama = True
        isian_nama.value = nama_profil
        rakit_halaman(page.width or 390)
        page.update()

    def batal_nama(e=None):
        nonlocal sedang_ubah_nama
        sedang_ubah_nama = False
        rakit_halaman(page.width or 390)
        page.update()

    async def simpan_nama(e=None):
        nonlocal nama_profil, sedang_ubah_nama
        nama = (isian_nama.value or "").strip()
        if not nama:
            isian_nama.error = "Nama belum diisi."
            page.update()
            return
        isian_nama.error = None
        nama_profil = nama
        sedang_ubah_nama = False
        await simpan_json("smartbudget_nama", nama)
        rakit_halaman(page.width or 390)
        page.update()

    def ubah_saldo_terlihat(e=None):
        nonlocal saldo_terlihat
        saldo_terlihat = not saldo_terlihat
        rakit_halaman(page.width or 390)
        page.update()

    def tampil(indeks):
        nonlocal indeks_aktif
        indeks_aktif = indeks
        rakit_halaman(page.width or 390)
        page.update()

    lebar_lama = page.width

    def saat_resize(e):
        # rakit ulang hanya jika lebar berubah (keyboard HP hanya mengubah tinggi)
        nonlocal lebar_lama
        if page.width != lebar_lama:
            lebar_lama = page.width
            rakit_halaman(page.width or 390)
            page.update()

    page.on_resize = saat_resize
    rakit_halaman(page.width or 390)
    page.update()


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")