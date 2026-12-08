# Phone screens for the Pausa short (system Python + Pillow). Writes tex/screen_{order,history,reto,ahorro}.png
# The order app is a generic, unbranded delivery app on purpose.
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, "tex"); os.makedirs(T, exist_ok=True)
W, H = 600, 1300
FONTS = [os.path.join(HERE, "..", "work", "Montserrat.ttf"), "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
def font(size, weight="Bold"):
    for p in FONTS:
        if os.path.exists(p):
            f = ImageFont.truetype(p, size)
            try: f.set_variation_by_name(weight)
            except Exception: pass
            return f
    return ImageFont.load_default()
CORAL = (255, 107, 91); GREEN = (34, 170, 110); INK = (24, 26, 30); MUTED = (120, 124, 132); BG = (247, 246, 242)

def center(d, y, txt, f, fill):
    w = d.textlength(txt, font=f); d.text(((W - w) / 2, y), txt, font=f, fill=fill)

def status(d, dark=False):
    c = (255, 255, 255) if dark else INK
    d.text((40, 28), "21:47", font=font(26, "SemiBold"), fill=c)
    d.rounded_rectangle((W - 92, 34, W - 44, 56), 6, outline=c, width=3); d.rectangle((W - 88, 38, W - 62, 52), fill=c)

# 1. generic delivery app: order summary
im = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(im); status(d)
d.text((40, 110), "Tu pedido", font=font(52, "ExtraBold"), fill=INK)
d.rounded_rectangle((40, 200, W - 40, 520), 28, fill=(255, 236, 214))
d.ellipse((190, 250, 410, 330), fill=(214, 140, 60)); d.rectangle((195, 330, 405, 350), fill=(80, 170, 70))
d.rectangle((192, 350, 408, 385), fill=(120, 60, 35)); d.rectangle((195, 385, 405, 400), fill=(250, 200, 60))
d.ellipse((190, 395, 410, 455), fill=(214, 140, 60))
y = 570
for name, price in (("Hamburguesa doble", "13,50 €"), ("Patatas grandes", "3,50 €"), ("Envío y servicio", "3,00 €")):
    d.text((40, y), name, font=font(34, "Medium"), fill=INK); w = d.textlength(price, font=font(34, "SemiBold"))
    d.text((W - 40 - w, y), price, font=font(34, "SemiBold"), fill=INK); y += 70
d.line((40, y + 10, W - 40, y + 10), fill=(230, 230, 230), width=3)
d.text((40, y + 40), "Total", font=font(44, "ExtraBold"), fill=INK); w = d.textlength("20,00 €", font=font(44, "ExtraBold"))
d.text((W - 40 - w, y + 40), "20,00 €", font=font(44, "ExtraBold"), fill=INK)
d.rounded_rectangle((40, H - 220, W - 40, H - 110), 55, fill=(255, 140, 40)); center(d, H - 195, "Pedir ahora", font(44, "ExtraBold"), (255, 255, 255))
im.save(os.path.join(T, "screen_order.png"))

# 2. the year in numbers (same generic app, order history)
im = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(im); status(d)
d.text((40, 110), "Tus pedidos", font=font(52, "ExtraBold"), fill=INK)
d.text((40, 190), "Este año", font=font(34, "Medium"), fill=MUTED)
center(d, 330, "156", font(190, "ExtraBold"), INK); center(d, 540, "pedidos", font(40, "SemiBold"), MUTED)
d.rounded_rectangle((40, 660, W - 40, 900), 30, fill=(255, 238, 235))
center(d, 690, "Gastado", font(36, "SemiBold"), CORAL); center(d, 750, "3.120 €", font(110, "ExtraBold"), CORAL)
im.save(os.path.join(T, "screen_history.png"))

# 3. Pausa: monthly challenge
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); status(d)
center(d, 110, "pausa", font(56, "ExtraBold"), INK)
center(d, 250, "Tu reto de este mes", font(38, "SemiBold"), MUTED)
center(d, 330, "13 → 6", font(150, "ExtraBold"), INK); center(d, 510, "pedidos al mes", font(40, "SemiBold"), MUTED)
d.rounded_rectangle((60, 640, W - 60, 676), 18, fill=(225, 224, 218)); d.rounded_rectangle((60, 640, 60 + (W - 120) * 0.35, 676), 18, fill=GREEN)
center(d, 700, "2 de 6 pedidos usados", font(32, "Medium"), MUTED)
d.rounded_rectangle((40, 800, W - 40, 980), 30, fill=(228, 245, 236))
center(d, 825, "Ahorro estimado", font(34, "SemiBold"), GREEN); center(d, 875, "140 € / mes", font(64, "ExtraBold"), GREEN)
d.rounded_rectangle((40, H - 220, W - 40, H - 110), 55, fill=INK); center(d, H - 195, "Registrar un pedido", font(40, "Bold"), (255, 255, 255))
im.save(os.path.join(T, "screen_reto.png"))

# 4. Pausa: yearly saving
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); status(d)
center(d, 110, "pausa", font(56, "ExtraBold"), INK)
center(d, 300, "Ahorro en un año", font(40, "SemiBold"), MUTED)
center(d, 390, "1.680 €", font(122, "ExtraBold"), GREEN)
center(d, 580, "sin dejar de pedir", font(40, "SemiBold"), INK)
for i, h in enumerate((120, 180, 240, 300, 360, 420)):
    x = 90 + i * 75; d.rounded_rectangle((x, 1080 - h, x + 50, 1080), 12, fill=GREEN if i == 5 else (190, 225, 205))
im.save(os.path.join(T, "screen_ahorro.png"))
print("screens ->", T)
