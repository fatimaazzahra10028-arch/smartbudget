"""Membuat assets/icon.png, icon_adaptive.png, splash.png (huruf S putih di gradasi biru)."""
from PIL import Image, ImageDraw, ImageFont
import glob, os

def cari_font():
    # Windows / macOS dulu, lalu Linux
    for f in (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf"):
        if os.path.exists(f):
            return f
    for pola in ["/usr/share/fonts/**/*Bold.ttf", "/usr/share/fonts/**/*-Bold.ttf"]:
        for f in sorted(glob.glob(pola, recursive=True)):
            if any(k in f for k in ("DejaVuSans-Bold", "LiberationSans-Bold", "NotoSans-Bold")):
                return f
    return sorted(glob.glob("/usr/share/fonts/**/*Bold*.ttf", recursive=True))[0]

# jalankan dari folder utama proyek: python tools/buat_ikon.py
os.makedirs("assets", exist_ok=True)
FONT = cari_font()
A, B = (0x32, 0xAD, 0xE6), (0x00, 0x7A, 0xFF)  # sama dengan logo "S" di aplikasi

def gradasi(w, h):
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        for x in range(w):
            t = (x + y) / (w + h - 2)
            px[x, y] = tuple(int(A[i] + (B[i] - A[i]) * t) for i in range(3))
    return img

def huruf_s(kanvas, lebar_maks):
    """Gambar S putih bold tepat di tengah (berdasarkan bbox glyph)."""
    ukuran = 100
    while True:
        font = ImageFont.truetype(FONT, ukuran)
        l, t, r, b = font.getbbox("S")
        if (r - l) >= lebar_maks or ukuran > 2000: break
        ukuran += 4
    l, t, r, b = font.getbbox("S")
    W, H = kanvas.size
    ImageDraw.Draw(kanvas).text(((W - (r - l)) / 2 - l, (H - (b - t)) / 2 - t),
                                "S", font=font, fill="white")

N = 1024
# ikon utama: rounded-square
dasar = gradasi(N, N).convert("RGBA")
mask = Image.new("L", (N, N), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, N - 1, N - 1), radius=230, fill=255)
ikon = Image.new("RGBA", (N, N), (0, 0, 0, 0)); ikon.paste(dasar, (0, 0), mask)
huruf_s(ikon, int(N * 0.50))   # S <= 60% lebar kanvas (dipakai 50%)
ikon.save("assets/icon.png")

# ikon adaptif: foreground transparan (zona aman 66%), background biru
fg = Image.new("RGBA", (N, N), (0, 0, 0, 0)); huruf_s(fg, int(N * 0.36))
fg.save("assets/icon_adaptive_foreground.png")
fg.save("assets/icon_android.png")   # dipakai flet build untuk ikon Android
gradasi(N, N).save("assets/icon_adaptive_background.png")

# splash: latar biru polos dengan logo
sp = Image.new("RGBA", (1024, 1024), (0x00, 0x7A, 0xFF, 255))
kotak = ikon.resize((400, 400), Image.LANCZOS)
sp.paste(kotak, (312, 312), kotak)
sp.save("assets/splash.png")
print("font:", FONT)