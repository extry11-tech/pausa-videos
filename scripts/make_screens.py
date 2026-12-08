# The 4 phone screens for one script, in its language and currency (Pillow):
#   python make_screens.py <guion.json> <out_dir>  -> screen_order / screen_history / screen_reto / screen_ahorro .png
# The order app is a generic, unbranded delivery app on purpose. Numbers come from the script's checked calculations.
import os, sys, json, re
from PIL import Image, ImageDraw, ImageFont
G = json.load(open(sys.argv[1], encoding="utf-8")); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
MK = G.get("mercado", "ES"); EN = G.get("idioma", "es") == "en"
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

def money(v, dec=False):
    if MK == "ES":
        s = f"{v:,.2f}" if dec else f"{round(v):,}"; s = s.replace(",", "X").replace(".", ",").replace("X", "."); return s + " €"
    s = f"{v:,.2f}" if dec else f"{round(v):,}"
    return {"MX": "$" + s, "US": "$" + s, "UK": "£" + s}[MK]
T = {"order": "Your order" if EN else "Tu pedido", "total": "Total", "cta": "Order now" if EN else "Pedir ahora",
     "fees": "Delivery & service" if EN else "Envío y servicio", "orders": "Your orders" if EN else "Tus pedidos",
     "year": "This year" if EN else "Este año", "n_orders": "orders" if EN else "pedidos", "spent": "Spent" if EN else "Gastado",
     "challenge": "Your challenge this month" if EN else "Tu reto de este mes", "per_month": "orders a month" if EN else "pedidos al mes",
     "est": "Estimated savings" if EN else "Ahorro estimado", "log": "Log an order" if EN else "Registrar un pedido",
     "saved_year": "Saved in a year" if EN else "Ahorro en un año", "still": "without giving it up" if EN else "sin dejar de pedir",
     "used": "2 of {m} orders used" if EN else "2 de {m} pedidos usados", "mo": "/ month" if EN else "/ mes"}
FOOD = {"ES": ("Hamburguesa doble", "Patatas grandes"), "MX": ("Tacos al pastor", "Agua de horchata"),
        "US": ("Double cheeseburger", "Large fries"), "UK": ("Chicken tikka masala", "Garlic naan")}[MK]

# numbers from the checked calculations
C = G.get("cuentas", [])
nums = lambda op: [float(x) for x in re.findall(r"\d+(?:\.\d+)?", op)]
price = nums(C[0]["operacion"])[0] if C else 20.0
spent = max((c["resultado"] for c in C), default=price * 156)
saving = None
for b in G["beats"]:
    if b["fase"] in ("resolucion", "final"):
        for p in b["planos"]:
            if p.get("cifra"):
                v = re.sub(r"[.,](?=\d{3}(?!\d))", "", p["cifra"]); m = re.search(r"\d+", v)
                if m and int(m.group()) > price: saving = int(m.group())
if saving is None: saving = min((c["resultado"] for c in C if c["resultado"] != spent), default=round(spent / 2))
n_orders = round(spent / price) if price else 0
saving_year = saving if saving > spent / 6 else saving * 12          # a monthly saving shows as yearly on the last screen
per_week = round(n_orders / 52) if n_orders else 3
m_from = max(2, round(per_week * 52 / 12)); m_to = max(1, m_from - round(saving_year / 12 / price))   # challenge consistent with the saving

def center(d, y, txt, f, fill):
    w = d.textlength(txt, font=f); d.text(((W - w) / 2, y), txt, font=f, fill=fill)
def fitc(d, y, txt, size, fill, weight="ExtraBold", maxw=W - 60):
    while size > 30 and d.textlength(txt, font=font(size, weight)) > maxw: size -= 4
    center(d, y, txt, font(size, weight), fill)
def status(d):
    d.text((40, 28), "21:47", font=font(26, "SemiBold"), fill=INK)
    d.rounded_rectangle((W - 92, 34, W - 44, 56), 6, outline=INK, width=3); d.rectangle((W - 88, 38, W - 62, 52), fill=INK)

# 1. order
im = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(im); status(d)
d.text((40, 110), T["order"], font=font(52, "ExtraBold"), fill=INK)
d.rounded_rectangle((40, 200, W - 40, 520), 28, fill=(255, 236, 214))
d.ellipse((190, 250, 410, 330), fill=(214, 140, 60)); d.rectangle((195, 330, 405, 350), fill=(80, 170, 70))
d.rectangle((192, 350, 408, 385), fill=(120, 60, 35)); d.rectangle((195, 385, 405, 400), fill=(250, 200, 60)); d.ellipse((190, 395, 410, 455), fill=(214, 140, 60))
y = 570
for name, frac in ((FOOD[0], 0.65), (FOOD[1], 0.2), (T["fees"], 0.15)):
    pr = money(price * frac, dec=True)
    d.text((40, y), name, font=font(32, "Medium"), fill=INK); w = d.textlength(pr, font=font(32, "SemiBold")); d.text((W - 40 - w, y), pr, font=font(32, "SemiBold"), fill=INK); y += 70
d.line((40, y + 10, W - 40, y + 10), fill=(230, 230, 230), width=3)
tot = money(price, dec=True)
d.text((40, y + 40), T["total"], font=font(44, "ExtraBold"), fill=INK); w = d.textlength(tot, font=font(44, "ExtraBold")); d.text((W - 40 - w, y + 40), tot, font=font(44, "ExtraBold"), fill=INK)
d.rounded_rectangle((40, H - 220, W - 40, H - 110), 55, fill=(255, 140, 40)); center(d, H - 195, T["cta"], font(44, "ExtraBold"), (255, 255, 255))
im.save(os.path.join(OUT, "screen_order.png"))
# 2. history
im = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(im); status(d)
d.text((40, 110), T["orders"], font=font(52, "ExtraBold"), fill=INK); d.text((40, 190), T["year"], font=font(34, "Medium"), fill=MUTED)
fitc(d, 330, str(n_orders), 190, INK); center(d, 540, T["n_orders"], font(40, "SemiBold"), MUTED)
d.rounded_rectangle((40, 660, W - 40, 900), 30, fill=(255, 238, 235))
center(d, 690, T["spent"], font(36, "SemiBold"), CORAL); fitc(d, 750, money(spent), 110, CORAL)
im.save(os.path.join(OUT, "screen_history.png"))
# 3. Pausa challenge
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); status(d)
center(d, 110, "pausa", font(56, "ExtraBold"), INK); center(d, 250, T["challenge"], font(36, "SemiBold"), MUTED)
fitc(d, 330, f"{m_from} → {m_to}", 150, INK); center(d, 510, T["per_month"], font(40, "SemiBold"), MUTED)
d.rounded_rectangle((60, 640, W - 60, 676), 18, fill=(225, 224, 218)); d.rounded_rectangle((60, 640, 60 + (W - 120) * 0.35, 676), 18, fill=GREEN)
center(d, 700, T["used"].format(m=m_to), font(30, "Medium"), MUTED)
d.rounded_rectangle((40, 800, W - 40, 980), 30, fill=(228, 245, 236))
center(d, 825, T["est"], font(34, "SemiBold"), GREEN); fitc(d, 875, f"{money(saving_year / 12)} {T['mo']}", 64, GREEN)
d.rounded_rectangle((40, H - 220, W - 40, H - 110), 55, fill=INK); center(d, H - 195, T["log"], font(40, "Bold"), (255, 255, 255))
im.save(os.path.join(OUT, "screen_reto.png"))
# 4. Pausa saving
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); status(d)
center(d, 110, "pausa", font(56, "ExtraBold"), INK); center(d, 300, T["saved_year"], font(40, "SemiBold"), MUTED)
fitc(d, 390, money(saving_year), 122, GREEN); center(d, 580, T["still"], font(40, "SemiBold"), INK)
for i, h in enumerate((120, 180, 240, 300, 360, 420)):
    x = 90 + i * 75; d.rounded_rectangle((x, 1080 - h, x + 50, 1080), 12, fill=GREEN if i == 5 else (190, 225, 205))
im.save(os.path.join(OUT, "screen_ahorro.png"))
print("screens", MK, "price", price, "spent", spent, "saving/yr", saving_year, "challenge", m_from, "->", m_to, "->", OUT)
